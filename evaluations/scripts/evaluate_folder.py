import psycopg2
from psycopg2 import pool
import json
import pandas as pd
from tqdm import tqdm
import sys
import os
import glob
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from google import genai
from google.genai import types
import sqlparse 
from sqlparse.sql import Identifier, IdentifierList, Comparison, Where, Function, Parenthesis

load_dotenv("../.env")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

INPUT_FOLDER = "" 
OUTPUT_FOLDER = ""       
SCHEMA_FILE = "" 

DB_CONFIG = {
    "dbname": "database", 
    "user": "postgres",   
    "password": "pwd",    
    "host": "localhost",
    "port": "5432",
    "options": "-c statement_timeout=300000" 
}

# Threading Config
MAX_THREADS = 9

def load_schema(path):
    """Loads the schema content from text file."""
    try:
        if not path: return "No schema provided."
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"⚠️ Warning: Schema file not found at {path}. LLM Judge will run without schema.")
        return "No schema provided."

def normalize_sql(sql_query):
    """Cleans and standardizes SQL string for Exact Match comparison."""
    if not isinstance(sql_query, str):
        return ""
    query = sql_query.replace("public.", "")
    query = query.strip() 
    if query.endswith(';'):
        query = query[:-1]
    query = ' '.join(query.split())
    return query

def extract_sql_signature(sql):
    """Extracts structural signature, recursing into functions to ignore aliases."""
    if not isinstance(sql, str) or not sql.strip():
        return [], []
    
    clean_sql = sqlparse.format(sql, strip_comments=True, reindent=False, keyword_case='upper')
    parsed = sqlparse.parse(clean_sql)[0]
    
    keywords = []
    identifiers = []
    
    def extract_from_token(token):
        if token.ttype in sqlparse.tokens.Keyword or token.ttype in sqlparse.tokens.Keyword.DML:
            keywords.append(token.value.upper())
        
        elif isinstance(token, Identifier):
            has_complex_child = False
            for child in token.tokens:
                if isinstance(child, (Function, Parenthesis)):
                    extract_from_token(child)
                    has_complex_child = True
            
            if not has_complex_child:
                real_name = token.get_real_name()
                if real_name:
                    identifiers.append(real_name.lower())
                else:
                    identifiers.append(token.value.lower())
                
        elif isinstance(token, IdentifierList):
            for identifier in token.get_identifiers():
                extract_from_token(identifier)
        
        elif isinstance(token, (Comparison, Where)):
             for child in token.tokens:
                 extract_from_token(child)
                 
        elif token.is_group:
            for child in token.tokens:
                extract_from_token(child)
                
    extract_from_token(parsed)
    return sorted(keywords), sorted(identifiers)

def is_structural_match(sql1, sql2):
    k1, i1 = extract_sql_signature(sql1)
    k2, i2 = extract_sql_signature(sql2)
    return k1 == k2 and i1 == i2

def fetch_query_results(cursor, query):
    """Executes query and returns results for Execution Accuracy."""
    try:
        cursor.execute(query)
        if cursor.description is None:
            return []
        
        results = cursor.fetchall()
        
        return [tuple(str(cell) for cell in row) for row in results]
    
    except psycopg2.Error as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": f"Non-SQL Error: {str(e)}"}

def evaluate_sql_plausibility(llm_client, question, sql_predicted, db_schema):
    """
    Uses Gemini to judge validity including DB Schema context, with API rate limit handling.
    """
    if not llm_client:
        return False, "LLM not configured"

    if not sql_predicted or sql_predicted.strip() == "":
        return False, "Empty prediction"

    prompt = f"""
    You are a senior SQL Expert and Data Science evaluator.
    
    Task: Determine if the PREDICTED_SQL is a valid, logical SQL query that answers the natural language QUESTION, given the Database Schema.

    Context:
    --- DATABASE SCHEMA ---
    {db_schema}
    -----------------------
    
    - Question: "{question}"
    - Predicted SQL: "{sql_predicted}"

    Instructions:
    1. Analyze the intent of the QUESTION.
    2. Check the SCHEMA to understand table names, column names, and relationships.
    3. Acknowledge ambiguities in natural language.
    4. If the Predicted SQL represents *any* reasonable and valid interpretation of the question using the provided schema, judge it as CORRECT (true).
    5. If the SQL logic completely fails, judge it as INCORRECT (false).
    
    Output format:
    Return ONLY a JSON object with two keys: "judgment" (boolean: true or false) and "reason" (string: a short explanation).
    """

    max_retries = 4
    for attempt in range(max_retries):
        try:
            response = llm_client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                    thinking_config=types.ThinkingConfig(thinking_budget=-1)
                ),
            )
            result = json.loads(response.text)
            return result.get("judgment", False), result.get("reason", "No reason provided")

        except Exception as e:
            if attempt < max_retries - 1:
                # Wait 2, 4, 8 seconds based on the attempt number
                time.sleep(2 ** attempt) 
            else:
                return False, f"LLM Error after {max_retries} attempts: {str(e)}"

def process_single_file(file_path, db_pool, db_schema):
    file_name = os.path.basename(file_path)
    print(f"🔄 [{file_name}] Starting processing...")

    conn = None
    try:
        conn = db_pool.getconn() 
        cursor = conn.cursor()
        
        llm_client = None
        if GEMINI_API_KEY:
            llm_client = genai.Client(api_key=GEMINI_API_KEY)

        with open(file_path, 'r', encoding='utf-8') as f:
            predictions = json.load(f)

        evaluation_results = []
        em_count = 0
        sm_count = 0
        ex_count = 0
        llm_count = 0
        total = len(predictions)

        for item in predictions:
            question = item.get("pergunta", "")
            sql_correto = item.get("sql_correto", "")
            sql_predito = item.get("sql_predito", "")

            # A1. Exact Match (Strict string comparison)
            norm_correto = normalize_sql(sql_correto)
            norm_predito = normalize_sql(sql_predito)


            is_exact_match = (norm_correto == norm_predito)
            if is_exact_match:
                em_count += 1

            # A2. Structural Match
            is_struct_match = is_structural_match(sql_correto, sql_predito)
            if is_struct_match:
                sm_count += 1

            # B. Execution Accuracy
            conn.rollback() 
            res_correto = fetch_query_results(cursor, sql_correto)
            conn.rollback()
            res_predito = fetch_query_results(cursor, sql_predito)

            is_ex_match = False
            err_pred = None
            err_corr = None

            if isinstance(res_correto, dict) and "error" in res_correto:
                err_corr = res_correto['error']
            if isinstance(res_predito, dict) and "error" in res_predito:
                err_pred = res_predito['error']

            if err_corr is None and err_pred is None:
                if res_correto == res_predito:
                    is_ex_match = True
                    ex_count += 1
            
            # C. LLM Judge
            is_llm_valid, llm_reason = evaluate_sql_plausibility(llm_client, question, sql_predito, db_schema)
            if is_llm_valid:
                llm_count += 1

            evaluation_results.append({
                "pergunta": question,
                "sql_correto": sql_correto,
                "sql_predito": sql_predito,
                "exact_match": is_exact_match,
                "structural_match": is_struct_match,
                "execution_match": is_ex_match,
                "llm_validity_match": is_llm_valid,
                "llm_reason": llm_reason,
                "erro_predito": err_pred,
                "erro_correto": err_corr
            })

        if OUTPUT_FOLDER:
            os.makedirs(OUTPUT_FOLDER, exist_ok=True)
            out_name = f"report_{os.path.splitext(file_name)[0]}.csv"
            out_path = os.path.join(OUTPUT_FOLDER, out_name)
            
            df = pd.DataFrame(evaluation_results)
            df.to_csv(out_path, index=False)

        return {
            "file": file_name,
            "total": total,
            "em": em_count,
            "sm": sm_count,
            "ex": ex_count,
            "llm": llm_count,
            "status": "success"
        }

    except Exception as e:
        print(f"❌ [{file_name}] Error: {e}")
        return {"file": file_name, "status": "error", "error": str(e)}
    
    finally:
        if conn:
            cursor.close()
            db_pool.putconn(conn)

def main():    
    print(f"Loading Schema from {SCHEMA_FILE}...")
    db_schema_content = load_schema(SCHEMA_FILE)

    try:
        db_pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=1,
            maxconn=MAX_THREADS + 2,
            **DB_CONFIG
        )
        print("DB Pool created.")
    except Exception as e:
        print(f"Failed to create DB pool: {e}")
        sys.exit(1)

    search_path = os.path.join(INPUT_FOLDER, "*.json") if INPUT_FOLDER else "*.json"
    json_files = glob.glob(search_path)
    
    if not json_files:
        print(f"No JSON files found in {INPUT_FOLDER or 'current directory'}")
        return

    print(f"Found {len(json_files)} files. Starting processing with {MAX_THREADS} threads...")

    aggregated_stats = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        future_to_file = {
            executor.submit(process_single_file, f, db_pool, db_schema_content): f 
            for f in json_files
        }

        for future in tqdm(as_completed(future_to_file), total=len(json_files), desc="Processing Files"):
            result = future.result()
            aggregated_stats.append(result)

    if db_pool:
        db_pool.closeall()
        print("DB Pool closed.")

    print("\n" + "="*75)
    print(f"{'File':<35} | {'Tot':<5} | {'EM %':<6} | {'SM %':<6} | {'EX %':<6} | {'LLM %':<6}")
    print("-" * 90)

    for stat in aggregated_stats:
        if stat['status'] == 'error':
            print(f"{stat['file']:<35} | ERROR: {stat.get('error', 'Unknown')}")
            continue
        
        total = stat['total']
        if total > 0:
            em_p = (stat['em'] / total) * 100
            sm_p = (stat['sm'] / total) * 100
            ex_p = (stat['ex'] / total) * 100
            llm_p = (stat['llm'] / total) * 100
            print(f"{stat['file']:<35} | {total:<5} | {em_p:<6.2f} | {sm_p:<6.2f} | {ex_p:<6.2f} | {llm_p:<6.2f}")
        else:
            print(f"{stat['file']:<35} | 0     | N/A    | N/A    | N/A    | N/A")

if __name__ == "__main__":
    main()