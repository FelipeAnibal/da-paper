import pandas as pd
from deep_translator import GoogleTranslator
import time
import os
from tqdm import tqdm

# --- CONFIGURATION ---
# List of input CSVs to process
INPUT_FILES = [
    "../../datasets/original/train_base_classified.csv"
]

# Output file path
OUTPUT_FILE = "../../datasets/train_augmented_backtranslation.csv"

SLEEP_DELAY = 0.3

def multi_hop_back_translate_logic(text):
    """
    Performs a multi-hop translation chain:
    PT -> EN -> FR -> PT
    
    This forces the sentence through two different intermediate representations,
    increasing the likelihood of lexical and structural variation.
    """
    if not isinstance(text, str) or not text.strip():
        return text

    try:
        # Step 1: Portuguese -> English
        text_en = GoogleTranslator(source='pt', target='en').translate(text)
        
        # Step 2: English -> French
        text_fr = GoogleTranslator(source='en', target='fr').translate(text_en)
        
        # Step 3: French -> Portuguese
        text_pt_final = GoogleTranslator(source='fr', target='pt').translate(text_fr)
        
        return text_pt_final

    except Exception as e:
        print(f"\n[Warning] Multi-hop translation failed for '{text}': {e}")
        return text

def process_files(input_files, output_file):
    all_dfs = []
    
    print("--- Loading Data ---")
    for f in input_files:
        if os.path.exists(f):
            print(f"Loading {f}...")
            df = pd.read_csv(f)
            all_dfs.append(df)
        else:
            print(f"[Error] File not found: {f}")
    
    if not all_dfs:
        print("No valid input files found. Exiting.")
        return

    full_df = pd.concat(all_dfs, ignore_index=True)
    
    required_cols = ['Question', 'SQL_Query', 'Difficulty', 'Is_Geospacial']
    if not all(col in full_df.columns for col in required_cols):
        print(f"Error: Input CSVs must contain columns: {required_cols}")
        return

    print(f"\n--- Starting Multi-hop Backtranslation (PT->EN->FR->PT) for {len(full_df)} rows ---")
    
    augmented_rows = []
    
    for _, row in tqdm(full_df.iterrows(), total=len(full_df), unit="row"):
        original_question = row['Question']
        
        new_question = multi_hop_back_translate_logic(original_question)
        
        new_row_data = {
            'Question': new_question,              # The new augmented question
            'Original_Question': original_question,# Saved for reference
            'SQL_Query': row['SQL_Query'],
            'Difficulty': row['Difficulty'],
            'Is_Geospacial': row['Is_Geospacial']
        }
        
        augmented_rows.append(new_row_data)
        
        time.sleep(SLEEP_DELAY)

    augmented_df = pd.DataFrame(augmented_rows)
    
    augmented_df.to_csv(output_file, index=False)
    
    print(f"\n Processing Complete!")
    print(f"Augmented dataset saved to: {output_file}")

    changed_count = sum(augmented_df['Question'] != augmented_df['Original_Question'])
    print(f"Total Rows: {len(augmented_df)}")
    print(f"Successfully Varied Questions: {changed_count} ({changed_count/len(augmented_df):.1%})")

if __name__ == "__main__":
    process_files(INPUT_FILES, OUTPUT_FILE)