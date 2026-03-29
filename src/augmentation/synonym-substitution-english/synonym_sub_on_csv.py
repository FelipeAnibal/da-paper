import spacy
import random
import nltk
import inflect
import torch
import pandas as pd
import os
import time
from tqdm import tqdm
from nltk.corpus import wordnet as wn
from transformers import pipeline, AutoTokenizer, AutoModelForMaskedLM

INPUT_FILES = [
    "../../../datasets/original/train_base_classified.csv"
]


OUTPUT_FILE = "../../../datasets/augmented/train_augmented_translation_synonym.csv"

REQUIRED_COLS = ['Question', 'SQL_Query', 'Difficulty', 'Is_Geospacial']

NUM_CANDIDATES_TO_GENERATE = 5

# --- Download/Load Models & Tools ---

print("Checking NLTK data...")
try:
    wn.synsets("test", lang="eng")
except nltk.downloader.DownloadError:
    print("Downloading NLTK data...")
    nltk.download('wordnet')
    nltk.download('omw-1.4')

print("\nLoading models (this may take a few moments)...")

# Load Spacy (English)
try:
    nlp = spacy.load("en_core_web_lg")
except OSError:
    print("❌ SpaCy model 'en_core_web_lg' not found.")
    print("Please run: python -m spacy download en_core_web_lg")
    exit()

# Determine device (GPU if available)
device = 0 if torch.cuda.is_available() else -1
print(f"Using device for pipelines: {'GPU' if device == 0 else 'CPU'}")

# Initialize translation pipelines (using UNICAMP models for PT-EN)
try:
    pt_to_en_translator = pipeline('text2text-generation', model='unicamp-dl/translation-pt-en-t5', device=device)
    en_to_pt_translator = pipeline('text2text-generation', model='unicamp-dl/translation-en-pt-t5', device=device)
except Exception as e:
    print(f"Error loading translation models: {e}")
    exit()

# Initialize the English RoBERTa Scorer
try:
    scorer_tokenizer = AutoTokenizer.from_pretrained('roberta-base')
    scorer_model = AutoModelForMaskedLM.from_pretrained('roberta-base')
    scorer_model.eval()
    if device == 0:
        scorer_model.to('cuda')
except Exception as e:
    print(f"Error loading RoBERTa: {e}")
    exit()

p = inflect.engine()
print("Models loaded successfully!")


# --- Helper Functions (English Synonym Logic) ---

def get_synonyms_en(word, original_token):
    """Gets English synonyms and sorts them by contextual similarity."""
    synonyms = set()
    for synset in wn.synsets(word, lang='eng'):
        for lemma in synset.lemmas(lang='eng'):
            synonym_name = lemma.name().replace('_', ' ')
            if ' ' not in synonym_name and synonym_name.lower() != word.lower():
                synonyms.add(synonym_name)
    
    synonym_docs = [nlp(s) for s in synonyms]
    valid_synonyms = [s for s in synonym_docs if s.has_vector and s.vector_norm]
    valid_synonyms.sort(key=lambda x: original_token.similarity(x), reverse=True)
    return [s.text for s in valid_synonyms]

def inflect_english_word(synonym_lemma, original_token):
    """Handles basic English inflection."""
    if original_token.tag_ == 'NNS':
        return p.plural(synonym_lemma)
    if original_token.tag_ == 'VBD':
        if synonym_lemma.endswith('e'): return synonym_lemma + 'd'
        return synonym_lemma + 'ed'
    return synonym_lemma

def score_sentence_en(sentence):
    """Scores an English sentence using RoBERTa. Higher score is better (less negative)."""
    device_str = 'cuda' if torch.cuda.is_available() else 'cpu'
    with torch.no_grad():
        tensor_input = scorer_tokenizer.encode(sentence, add_special_tokens=True, return_tensors='pt').to(device_str)
        outputs = scorer_model(tensor_input, labels=tensor_input)
        loss = outputs.loss
        return -loss.item()

def synonym_replacement_en_pipeline(sentence, num_variations=5):
    """Generates multiple augmented English sentences."""
    doc = nlp(sentence)
    augmented_sentences = set()
    
    replaceable_tokens = [t for t in doc if t.pos_ in ['NOUN', 'VERB', 'ADJ'] and not t.is_stop and t.has_vector]
    if not replaceable_tokens:
        return []

    attempts = 0
    max_attempts = len(replaceable_tokens) * 3
    
    while len(augmented_sentences) < num_variations and attempts < max_attempts:
        attempts += 1
        token_to_replace = random.choice(replaceable_tokens)
        synonyms = get_synonyms_en(token_to_replace.lemma_, token_to_replace)

        if synonyms:
            for synonym_lemma in synonyms[:2]:
                inflected_synonym = inflect_english_word(synonym_lemma, token_to_replace)
                new_sentence = sentence.replace(token_to_replace.text, inflected_synonym, 1)

                if new_sentence.lower() != sentence.lower():
                    augmented_sentences.add(new_sentence)
                    break
        
    return list(augmented_sentences)


# --- Main Execution Logic ---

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
    
    print("\n--- Starting Cross-Lingual Synonym Augmentation ---")
    
    for _, row in tqdm(full_df.iterrows(), total=len(full_df), unit="row"):
        original_q = row['Question']

        final_new_question = original_q 

        if isinstance(original_q, str) and original_q.strip():
            try:
                # Step 1: Translate PT -> EN
                translated_en = pt_to_en_translator(original_q)[0]['generated_text']
                
                # Step 2: Generate synonyms in English
                english_variations = synonym_replacement_en_pipeline(translated_en, NUM_CANDIDATES_TO_GENERATE)
                
                if english_variations:
                    # Step 3: Score and rank
                    scored_candidates = [(score_sentence_en(var), var) for var in english_variations]
                    scored_candidates.sort(key=lambda x: x[0], reverse=True)
                    
                    # Pick best English variant
                    best_augmented_en = scored_candidates[0][1]
                    
                    # Step 4: Translate back EN -> PT
                    back_translated_pt = en_to_pt_translator(best_augmented_en)[0]['generated_text']
                    
                    final_new_question = back_translated_pt

            except Exception as e:
                pass
        
        new_row_data = {
            'Question': final_new_question,    # The NEW question
            'Original_Question': original_q,   # Saved for reference
            'SQL_Query': row['SQL_Query'],
            'Difficulty': row['Difficulty'],
            'Is_Geospacial': row['Is_Geospacial']
        }

        augmented_rows.append(new_row_data)

    # Save
    augmented_df = pd.DataFrame(augmented_rows)
    
    abs_output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), output_file))
    os.makedirs(os.path.dirname(abs_output_path), exist_ok=True)
    
    augmented_df.to_csv(abs_output_path, index=False)
    
    print(f"\nProcessing Complete!")
    print(f"Saved to: {abs_output_path}")
    
    # Simple stat
    changed = sum(augmented_df['Question'] != augmented_df['Original_Question'])
    print(f"Variation Rate: {changed}/{len(augmented_df)} ({changed/len(augmented_df):.1%})")

if __name__ == "__main__":
    process_files(INPUT_FILES, OUTPUT_FILE)