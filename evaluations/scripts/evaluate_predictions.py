import psycopg2
import json
import pandas as pd
from tqdm import tqdm
import sys
import os
import re
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv("../.env")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

llm_client = None
if GEMINI_API_KEY:
    try:
        llm_client = genai.Client(api_key=GEMINI_API_KEY)
        print("Gemini API Key found. LLM-as-a-Judge is ACTIVE.")
    except Exception as e:
        print(f"Error initializing GenAI client: {e}")
        print("LLM-as-a-Judge will be skipped.")
else:
    print("GEMINI_API_KEY not found in .env file.")
    print("LLM-as-a-Judge will be skipped.")

DB_CONFIG = {
    "dbname": "database",
    "user": "postgres",
    "password": "pwd",
    "host": "localhost",
    "port": "5432",
    "options": "-c statement_timeout=300000" 
}

JSON_INPUT_FILE = "../fine-tunning/predictions/predictions_detailed_schema.json"
RESULTS_OUTPUT_FILE = "./evaluation_reports/report_predictions_detailed_schema.csv"

def normalize_sql(sql_query):
    """Cleans and standardizes SQL string for Exact Match comparison."""
    if not isinstance(sql_query, str):
        return ""
    query = sql_query.replace("public.", "")
    query = query.strip().lower()
    if query.endswith(';'):
        query = query[:-1]
    query = ' '.join(query.split())
    return query

def fetch_query_results(cursor, query):
    """Executes query and returns set of string tuples for Execution Accuracy."""
    try:
        cursor.execute(query)
        if cursor.description is None:
            return set()
        results = cursor.fetchall()
        results_as_strings = []
        for row in results:
            string_tuple = tuple(str(cell) for cell in row)
            results_as_strings.append(string_tuple)
        return set(results_as_strings)
    except psycopg2.Error as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": f"Non-SQL Error: {str(e)}"}

def evaluate_sql_plausibility(question, sql_predicted):
    """
    Uses Gemini to judge if the predicted SQL is a VALID interpretation of the question,
    considering ambiguities (e.g., 'São Paulo' as city vs state).
    Does NOT look at ground truth SQL to avoid bias.
    """
    if not llm_client:
        return False, "LLM not configured"

    if not sql_predicted or sql_predicted.strip() == "":
        return False, "Empty prediction"

    prompt = f"""
    You are a senior SQL Expert and Data Science evaluator.
    
    Task: Determine if the PREDICTED_SQL is a valid, logical SQL query that answers the natural language QUESTION.

    Context:
    - Question: "{question}"
    - Predicted SQL: "{sql_predicted}"

    Instructions:
    1. Analyze the intent of the QUESTION.
    2. Acknowledge ambiguities in natural language (e.g., "São Paulo" could be the City or the State; "Good schools" could imply different filters).
    3. If the Predicted SQL represents *any* reasonable and valid interpretation of the question, judge it as CORRECT (true).
    4. If the SQL logic completely fails to address the question (e.g., selects 'Students' when asked for 'Schools'), judge it as INCORRECT (false).
    
    Output format:
    Return ONLY a JSON object with two keys: "judgment" (boolean: true or false) and "reason" (string: a short explanation).
    Example: {{"judgment": true, "reason": "Valid interpretation treating São Paulo as a state"}}
    """

    try:
        response = llm_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
                thinking_config=types.ThinkingConfig(thinking_budget=-1)
            ),
            timeout=300
        )
        
        result = json.loads(response.text)
        return result.get("judgment", False), result.get("reason", "No reason provided")

    except Exception as e:
        return False, f"LLM Error (Timeout or other): {str(e)}"

def main():
    print(f"Loading predictions from: {JSON_INPUT_FILE}")
    try:
        with open(JSON_INPUT_FILE, 'r', encoding='utf-8') as f:
            predictions = json.load(f)
    except FileNotFoundError:
        print(f"ERROR: File '{JSON_INPUT_FILE}' not found.")
        sys.exit(1)
    
    print(f"Connecting to PostgreSQL at {DB_CONFIG['host']}...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("DB Connection established.")
    except psycopg2.OperationalError as e:
        print(f"DB Connection failed: {e}")
        sys.exit(1)

    # Metrics Counters
    total_count = 0
    em_count = 0
    ex_count = 0
    llm_plausibility_count = 0
    
    evaluation_results = []

    print(f"\n Starting evaluation of {len(predictions)} queries...")
    
    for item in tqdm(predictions):
        total_count += 1
        
        question = item.get("pergunta", "")
        sql_correto = item.get("sql_correto", "")
        sql_predito = item.get("sql_predito", "")

        # Exact Match (EM)
        sql_correto_norm = normalize_sql(sql_correto)
        sql_predito_norm = normalize_sql(sql_predito)
        is_exact_match = (sql_correto_norm == sql_predito_norm)
        if is_exact_match:
            em_count += 1
            
        # Execution Accuracy (EX)
        conn.rollback() 
        results_correto = fetch_query_results(cursor, sql_correto)
        conn.rollback()
        results_predito = fetch_query_results(cursor, sql_predito)
        
        is_execution_match = False
        erro_predito = None
        erro_correto = None

        if isinstance(results_correto, dict) and "error" in results_correto:
            erro_correto = results_correto['error']
        
        if isinstance(results_predito, dict) and "error" in results_predito:
            erro_predito = results_predito['error']
        
        if erro_correto is None and erro_predito is None:
            if results_correto == results_predito:
                is_execution_match = True
                ex_count += 1
        
        # LLM Plausibility Judge
        is_llm_valid, llm_reason = evaluate_sql_plausibility(question, sql_predito)
        
        if is_llm_valid:
            llm_plausibility_count += 1

        evaluation_results.append({
            "pergunta": question,
            "sql_correto": sql_correto,
            "sql_predito": sql_predito,
            "exact_match": is_exact_match,
            "execution_match": is_execution_match,
            "llm_validity_match": is_llm_valid,
            "llm_reason": llm_reason,
            "erro_predito": erro_predito,
            "erro_correto": erro_correto
        })

    cursor.close()
    conn.close()

    print("\n--- Final Evaluation Report ---")
    if total_count > 0:
        em_accuracy = (em_count / total_count) * 100
        ex_accuracy = (ex_count / total_count) * 100
        llm_accuracy = (llm_plausibility_count / total_count) * 100
        
        print(f"Total Queries: {total_count}")
        print(f"- Exact Match (EM):       {em_accuracy:.2f}%")
        print(f"- Execution (EX):         {ex_accuracy:.2f}%")
        print(f"- LLM Plausibility (Sem): {llm_accuracy:.2f}%")
        
        df_report = pd.DataFrame(evaluation_results)
        
        os.makedirs(os.path.dirname(RESULTS_OUTPUT_FILE), exist_ok=True)
        
        df_report.to_csv(RESULTS_OUTPUT_FILE, index=False)
        print(f"\nDetailed report saved to: {RESULTS_OUTPUT_FILE}")
    else:
        print("No queries evaluated.")

if __name__ == "__main__":
    main()