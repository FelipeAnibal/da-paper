import pandas as pd
from deep_translator import GoogleTranslator
import time
import os
from tqdm import tqdm


INPUT_FILES = [
    "../../datasets/original/train_base_classified.csv"
]

# Output file path
OUTPUT_FILE = "../../datasets/train_augmented_backtranslation.csv"

# Time to sleep between requests to avoid IP blocking (seconds)
SLEEP_DELAY = 0.2 

def back_translate_logic(text):
    """
    Performs the 2-step backtranslation strategy:
    1. PT -> EN -> PT
    2. If identical, try PT -> FR -> PT
    3. If still identical, return the result (same as original)
    """
    if not isinstance(text, str) or not text.strip():
        return text

    def translate_cycle(text, intermediate_lang):
        try:
            # Source -> Intermediate
            trans = GoogleTranslator(source='pt', target=intermediate_lang).translate(text)
            # Intermediate -> Source
            back = GoogleTranslator(source=intermediate_lang, target='pt').translate(trans)
            return back
        except Exception as e:
            print(f"\n[Warning] Translation failed for '{text}' via {intermediate_lang}: {e}")
            return text

    new_text = translate_cycle(text, 'en')

    if new_text.strip().lower() == text.strip().lower():
        new_text = translate_cycle(text, 'fr')
    
    return new_text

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

    print(f"\n--- Starting Backtranslation for {len(full_df)} rows ---")
    
    augmented_rows = []
    
    # Use tqdm for a progress bar
    for _, row in tqdm(full_df.iterrows(), total=len(full_df), unit="row"):
        original_question = row['Question']
        
        new_question = back_translate_logic(original_question)
        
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

    print(f"\nProcessing Complete!")
    print(f"Augmented dataset saved to: {output_file}")
    
    changed_count = sum(augmented_df['Question'] != augmented_df['Original_Question'])
    print(f"Total Rows: {len(augmented_df)}")
    print(f"Successfully Varied Questions: {changed_count} ({changed_count/len(augmented_df):.1%})")

if __name__ == "__main__":
    process_files(INPUT_FILES, OUTPUT_FILE)