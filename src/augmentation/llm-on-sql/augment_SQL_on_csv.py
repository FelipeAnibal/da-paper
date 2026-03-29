import os
import pandas as pd
import time
import random
from tqdm import tqdm
from dotenv import load_dotenv
from google import genai
from google.genai import types

INPUT_FILES = [
    "../../datasets/original/train_base_classified.csv"
]

OUTPUT_FILE = "../../datasets/augmented/train_augmented_llm_sql.csv"
SCHEMA_FILE = "../../database/database.sql"

REQUIRED_COLS = ['Question', 'SQL_Query', 'Difficulty', 'Is_Geospacial']

SLEEP_DELAY = 1.0

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)
    print("Gemini API configured successfully!")
else:
    print("Error: GEMINI_API_KEY not found. Please check your .env file.")
    exit()

def load_schema(schema_path):
    """Loads the database schema from a text file."""
    abs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), schema_path))
    try:
        with open(abs_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"⚠️ Warning: Schema file not found at {abs_path}. Augmentation quality may suffer.")
        return ""

DB_SCHEMA = load_schema(SCHEMA_FILE)

def generate_sql_variation(original_question, original_sql):
    """
    Uses Gemini to generate ONE valid SQL variation that is semantically equivalent.
    """
    if not isinstance(original_sql, str) or not original_sql.strip():
        return original_sql

    prompt = f"""
    You are an expert PostgreSQL Database Administrator.
    
    Task: Rewrite the following SQL query to be semantically identical but syntactically different.
    
    Guidelines:
    1. **Correctness is Paramout:** The new query MUST return exactly the same result set as the original query for the given User Question and Schema.
    2. **Variation Techniques:**
       - Use Common Table Expressions (CTEs) (`WITH ...`) instead of subqueries, or vice-versa.
       - Switch between explicit `JOIN` and implicit joins (though explicit is preferred, variation is the goal here).
       - Change `WHERE` clauses (e.g., `NOT EXISTS` vs `NOT IN` vs `LEFT JOIN ... WHERE NULL`).
       - Reorder conditions in `WHERE` or `AND` clauses.
    3. **Schema Compliance:** Use strictly the tables and columns defined in the schema below. Do not hallucinate columns.
    
    Input:
    - User Question: "{original_question}"
    - Original SQL: "{original_sql}"
    - Database Schema:
    ```sql
    {DB_SCHEMA}
    ```
    
    Output:
    Return ONLY the raw SQL code for the new query. Do not include markdown code blocks (```sql), comments, or explanations.
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.6,
                top_p=0.9,
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            ),
        )
        
        new_sql = response.text.strip()
        
        new_sql = new_sql.replace("```sql", "").replace("```", "").strip()
        
        return new_sql

    except Exception as e:
        print(f"\n⚠️ Warning: API Error for SQL generation: {e}")
        return original_sql

def process_files(input_files, output_file):
    all_dfs = []
    
    print("\n--- Loading Datasets ---")
    for f_path in input_files:
        abs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), f_path))
        
        if os.path.exists(abs_path):
            print(f"Loading: {abs_path}")
            df = pd.read_csv(abs_path)
            
            if not all(col in df.columns for col in REQUIRED_COLS):
                print(f"Skipping {f_path}: Missing columns.")
                continue
                
            all_dfs.append(df)
        else:
            print(f"File not found: {abs_path}")

    if not all_dfs:
        print("No valid data loaded. Exiting.")
        return

    full_df = pd.concat(all_dfs, ignore_index=True)
    print(f"Total rows to process: {len(full_df)}")

    augmented_rows = []
    
    print("\n--- Starting LLM SQL Augmentation ---")
    
    for _, row in tqdm(full_df.iterrows(), total=len(full_df), unit="row"):
        orig_q = row['Question']
        orig_sql = row['SQL_Query']
        
        new_sql = generate_sql_variation(orig_q, orig_sql)
        
        new_row_data = {
            'Question': orig_q,                # Question remains original
            'SQL_Query': new_sql,              # The NEW Augmented SQL (for training target)
            'Original_SQL_Query': orig_sql,    # Saved for reference
            'Difficulty': row['Difficulty'],
            'Is_Geospacial': row['Is_Geospacial']
        }
        
        augmented_rows.append(new_row_data)
        
        time.sleep(SLEEP_DELAY)

    augmented_df = pd.DataFrame(augmented_rows)
    
    abs_output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), output_file))
    os.makedirs(os.path.dirname(abs_output_path), exist_ok=True)
    
    augmented_df.to_csv(abs_output_path, index=False)
    
    print(f"\nProcessing Complete!")
    print(f"Saved to: {abs_output_path}")

if __name__ == "__main__":
    process_files(INPUT_FILES, OUTPUT_FILE)