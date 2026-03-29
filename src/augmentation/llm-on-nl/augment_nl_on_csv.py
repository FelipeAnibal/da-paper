import os
import pandas as pd
import time
from tqdm import tqdm
from dotenv import load_dotenv
from google import genai
from google.genai import types

INPUT_FILES = [
    "../../datasets/original/train_base_classified.csv"
]

OUTPUT_FILE = "../../datasets/augmented/train_augmented_llm_nl.csv"

REQUIRED_COLS = ['Question', 'SQL_Query', 'Difficulty', 'Is_Geospacial']

SLEEP_DELAY = 1.0

load_dotenv(".env")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)
    print("✅ Gemini API configured successfully!")
else:
    print("❌ Error: GEMINI_API_KEY not found. Please check your .env file.")
    exit()

def generate_paraphrase(original_sentence):
    """
    Uses Gemini to generate ONE distinct paraphrase for the given sentence in Portuguese.
    """
    if not isinstance(original_sentence, str) or not original_sentence.strip():
        return original_sentence

    prompt = f"""
    Atue como um especialista em linguística portuguesa e engenharia de dados.
    
    Tarefa: Reescreva a pergunta abaixo em Português, criando uma paráfrase distinta.
    
    Diretrizes para a Paráfrase:
    1. **Preservação Semântica:** O significado deve permanecer EXATAMENTE o mesmo. A nova pergunta deve poder ser respondida pela MESMA consulta SQL que a original. Não adicione filtros novos nem remova informações.
    2. **Variação Estrutural (Foco Principal):**
       - **Ordem das Palavras/Orações:** Inverta a ordem das cláusulas. Ex: "Liste as escolas em SP" -> "Em SP, quais escolas existem?".
       - **Estrutura Sintática:** Mude a construção. Se for uma pergunta direta ("Quantos..."), tente uma ordem imperativa ("Conte os...") ou indireta ("Gostaria de saber o número de...").
       - **Voz:** Se possível, alterne entre estruturas ativas e passivas ou reflexivas.
    3. **Variação Lexical:** Substitua palavras por sinônimos adequados ao contexto (ex: "cidade" <-> "município", "possuem" <-> "têm", "quais" <-> "liste").
    4. **Variação de Tom e formalidade:** Mude o tom das perguntas (ex: variando de formal para conversacional)
    
    Restrições:
    - NÃO adicione numeração, aspas, explicações ou texto introdutório.
    - A saída deve ser apenas a nova sentença.
    
    Pergunta Original: "{original_sentence}"
    Nova Pergunta:
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=1,
                top_p=0.9,
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            ),
        )
       
        new_text = response.text.strip()
        
        new_text = new_text.replace('"', '').replace("'", "")
        
        return new_text

    except Exception as e:
        print(f"\n⚠️ Warning: API Error for '{original_sentence[:30]}...': {e}")
        return original_sentence

def process_files(input_files, output_file):
    all_dfs = []
    
    print("\n--- Loading Datasets ---")
    for f_path in input_files:
        abs_path = os.path.abspath(os.path.join(os.path.dirname(__file__), f_path))
        
        if os.path.exists(abs_path):
            print(f"Loading: {abs_path}")
            df = pd.read_csv(abs_path)
            
            if not all(col in df.columns for col in REQUIRED_COLS):
                print(f"⚠️ Skipping {f_path}: Missing columns. Found: {df.columns.tolist()}")
                continue
                
            all_dfs.append(df)
        else:
            print(f"❌ File not found: {abs_path}")

    if not all_dfs:
        print("No valid data loaded. Exiting.")
        return

    full_df = pd.concat(all_dfs, ignore_index=True)
    print(f"Total rows to process: {len(full_df)}")

    augmented_rows = []
    
    print("\n--- Starting LLM Augmentation ---")
    
    for _, row in tqdm(full_df.iterrows(), total=len(full_df), unit="row"):
        original_q = row['Question']
        
        new_q = generate_paraphrase(original_q)
        
        new_row_data = {
            'Question': new_q,
            'Original_Question': original_q,
            'SQL_Query': row['SQL_Query'],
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
    
    changed = sum(augmented_df['Question'] != augmented_df['Original_Question'])
    print(f"Variation Rate: {changed}/{len(augmented_df)} ({changed/len(augmented_df):.1%})")

if __name__ == "__main__":
    process_files(INPUT_FILES, OUTPUT_FILE)