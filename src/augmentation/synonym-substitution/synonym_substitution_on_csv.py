import spacy
import torch
import random
import nltk
import pandas as pd
import os
import time
from tqdm import tqdm
from nltk.corpus import wordnet as wn
from transformers import BertTokenizer, BertForMaskedLM
from unidecode import unidecode

INPUT_FILES = [
    "../../datasets/original/train_base_classified.csv"
]

OUTPUT_FILE = "../../datasets/augmented/train_augmented_synonym.csv"

REQUIRED_COLS = ['Question', 'SQL_Query', 'Difficulty', 'Is_Geospacial']

NUM_CANDIDATES_TO_GENERATE = 5  # Generate 5 candidates and pick the best one

print("Checking NLTK data...")
try:
    wn.synsets("teste", lang="por")
except nltk.downloader.DownloadError:
    print("Downloading NLTK data...")
    nltk.download('wordnet')
    nltk.download('omw-1.4')

print("\nLoading models (this may take a moment)...")

try:
    nlp = spacy.load("pt_core_news_lg")
except OSError:
    print("SpaCy model 'pt_core_news_lg' not found.")
    print("Please run: python -m spacy download pt_core_news_lg")
    exit()

# Load BERT for scoring
try:
    tokenizer = BertTokenizer.from_pretrained('neuralmind/bert-large-portuguese-cased')
    model = BertForMaskedLM.from_pretrained('neuralmind/bert-large-portuguese-cased')
    model.eval()
    if torch.cuda.is_available():
        model.to('cuda')
    print("Models loaded successfully!")
except Exception as e:
    print(f"Error loading BERT: {e}")
    exit()


# --- Helper Functions (Synonym Logic) ---

def get_synonyms(word, original_token):
    synonyms = set()
    for synset in wn.synsets(word, lang='por'):
        for lemma in synset.lemmas(lang='por'):
            synonym_name = lemma.name().replace('_', ' ')
            if ' ' not in synonym_name and synonym_name.lower() != word.lower():
                synonyms.add(synonym_name)

    synonym_docs = [nlp(s) for s in synonyms]
    valid_synonyms = [
        s for s in synonym_docs if s.has_vector and s.vector_norm]
    valid_synonyms.sort(
        key=lambda x: original_token.similarity(x), reverse=True)
    return [s.text for s in valid_synonyms]


def get_gender(noun_lemma):
    if noun_lemma in ['dia', 'mapa', 'problema', 'poema', 'planeta']:
        return 'Masc'
    if noun_lemma in ['mão', 'foto', 'moto', 'tribo']:
        return 'Fem'
    if noun_lemma.endswith('os'):
        return 'Masc'
    if noun_lemma.endswith('as'):
        return 'Fem'
    if noun_lemma.endswith(('o', 'r', 'l', 'm')):
        return 'Masc'
    if noun_lemma.endswith(('a', 'dade', 'tude', 'ice', 'ção', 'gem')):
        return 'Fem'
    return None


def inflect_adjective(adjective_lemma, gender):
    if gender == 'Fem' and adjective_lemma.endswith('o'):
        return adjective_lemma[:-1] + 'a'
    if gender == 'Masc' and adjective_lemma.endswith('a'):
        return adjective_lemma[:-1] + 'o'
    return adjective_lemma


def inflect_article(article, gender):
    articles = {'Masc': {'a': 'o', 'as': 'os', 'uma': 'um', 'umas': 'uns'}, 'Fem': {
        'o': 'a', 'os': 'as', 'um': 'uma', 'uns': 'umas'}}
    if gender in articles and article.lower() in articles[gender]:
        return articles[gender][article.lower()]
    return article


def pluralize_noun(noun):
    if noun.endswith('s'):
        return noun
    if noun.endswith('ão'):
        return noun[:-2] + 'ões'
    if noun.endswith('m'):
        return noun[:-1] + 'ns'
    if noun.endswith(('r', 'z')):
        return noun + 'es'
    if noun.endswith(('al', 'el', 'ol', 'ul')):
        return noun[:-1] + 'is'
    return noun + 's'


def conjugate_verb(verb_lemma, original_token):
    morph = original_token.morph
    tense_key, person, number = morph.get("Tense", [""])[0], morph.get(
        "Person", [""])[0], morph.get("Number", [""])[0]
    person_map = {("1", "Sing"): 0, ("2", "Sing"): 1, ("3", "Sing")                  : 2, ("1", "Plur"): 3, ("2", "Plur"): 4, ("3", "Plur"): 5}
    person_idx = person_map.get((person, number))
    if person_idx is None:
        return verb_lemma
    tense_map = {"Pres": "Presente", "Imp": "Imperfeito", "Past": "Perfeito"}
    tense = tense_map.get(tense_key)
    if not tense:
        return verb_lemma
    irregular_verbs = {'ser': {'Presente': ['sou', 'és', 'é', 'somos', 'sois', 'são'], 'Imperfeito': ['era', 'eras', 'era', 'éramos', 'éreis', 'eram'], 'Perfeito': ['fui', 'foste', 'foi', 'fomos', 'fostes', 'foram']}, 'estar': {'Presente': ['estou', 'estás', 'está', 'estamos', 'estais', 'estão'], 'Imperfeito': ['estava', 'estavas', 'estava', 'estávamos', 'estáveis', 'estavam'], 'Perfeito': ['estive', 'estiveste', 'esteve', 'estivemos', 'estivestes', 'estiveram']}, 'ter': {'Presente': ['tenho', 'tens', 'tem', 'temos', 'tendes', 'têm'], 'Imperfeito': ['tinha', 'tinhas', 'tinha', 'tínhamos', 'tínheis', 'tinham'], 'Perfeito': ['tive', 'tiveste', 'teve', 'tivemos', 'tivestes', 'tiveram']}, 'ir': {'Presente': ['vou', 'vais', 'vai', 'vamos', 'ides', 'vão'], 'Imperfeito': ['ia', 'ias', 'ia', 'íamos', 'íeis', 'iam'], 'Perfeito': ['fui', 'foste', 'foi', 'fomos', 'fostes', 'foram']}, 'fazer': {'Presente': ['faço', 'fazes', 'faz', 'fazemos', 'fazeis', 'fazem'], 'Imperfeito': ['fazia', 'fazias', 'fazia', 'fazíamos', 'fazíeis', 'faziam'], 'Perfeito': ['fiz', 'fizeste', 'fez', 'fizemos', 'fizestes', 'fizeram']}, 'dizer': {
        'Presente': ['digo', 'dizes', 'diz', 'dizemos', 'dizeis', 'dizem'], 'Imperfeito': ['dizia', 'dizias', 'dizia', 'dizíamos', 'dizíeis', 'diziam'], 'Perfeito': ['disse', 'disseste', 'disse', 'dissemos', 'dissestes', 'disseram']}, 'poder': {'Presente': ['posso', 'podes', 'pode', 'podemos', 'podeis', 'podem'], 'Imperfeito': ['podia', 'podias', 'podia', 'podíamos', 'podíeis', 'podiam'], 'Perfeito': ['pude', 'pudeste', 'pôde', 'pudemos', 'pudestes', 'puderam']}, 'pôr': {'Presente': ['ponho', 'pões', 'põe', 'pomos', 'pondes', 'põem'], 'Imperfeito': ['punha', 'punhas', 'punha', 'púnhamos', 'púnheis', 'punham'], 'Perfeito': ['pus', 'puseste', 'pôs', 'pusemos', 'pusestes', 'puseram']}, 'vir': {'Presente': ['venho', 'vens', 'vem', 'vimos', 'vindes', 'vêm'], 'Imperfeito': ['vinha', 'vinhas', 'vinha', 'vínhamos', 'vínheis', 'vinham'], 'Perfeito': ['vim', 'vieste', 'veio', 'viemos', 'viestes', 'vieram']}, 'ver': {'Presente': ['vejo', 'vês', 'vê', 'vemos', 'vedes', 'veem'], 'Imperfeito': ['via', 'vias', 'via', 'víamos', 'víeis', 'viam'], 'Perfeito': ['vi', 'viste', 'viu', 'vimos', 'vistes', 'viram']}}
    if verb_lemma in irregular_verbs and tense in irregular_verbs[verb_lemma]:
        return irregular_verbs[verb_lemma][tense][person_idx]
    endings = {'ar': {'Presente': ['o', 'as', 'a', 'amos', 'ais', 'am'], 'Imperfeito': ['ava', 'avas', 'ava', 'ávamos', 'áveis', 'avam'], 'Perfeito': ['ei', 'aste', 'ou', 'amos', 'astes', 'aram']}, 'er': {'Presente': ['o', 'es', 'e', 'emos', 'eis', 'em'], 'Imperfeito': [
        'ia', 'ias', 'ia', 'íamos', 'íeis', 'iam'], 'Perfeito': ['i', 'este', 'eu', 'emos', 'estes', 'eram']}, 'ir': {'Presente': ['o', 'es', 'e', 'imos', 'is', 'em'], 'Imperfeito': ['ia', 'ias', 'ia', 'íamos', 'íeis', 'iam'], 'Perfeito': ['i', 'iste', 'iu', 'imos', 'istes', 'iram']}}
    stem = verb_lemma[:-2]
    verb_type = verb_lemma[-2:]
    if verb_type in endings and tense in endings[verb_type]:
        return stem + endings[verb_type][tense][person_idx]
    return verb_lemma


def score_sentence(sentence):
    """Calculates the perplexity/loss of a sentence using BERT."""
    device = model.device
    with torch.no_grad():
        tensor_input = tokenizer.encode(
            sentence, add_special_tokens=True, return_tensors='pt').to(device)
        outputs = model(tensor_input, labels=tensor_input)
        loss = outputs.loss
        return -loss.item() # Higher is better (less negative)


def synonym_replacement(original_sentence, num_variations=3):
    doc = nlp(original_sentence)
    augmented_sentences = set()
    replaceable_tokens = [t for t in doc if t.pos_ in [
        'NOUN', 'VERB', 'ADJ'] and not t.is_stop and t.has_vector]
    if not replaceable_tokens:
        return []
    attempts, max_attempts = 0, len(replaceable_tokens) * 20
    while len(augmented_sentences) < num_variations and attempts < max_attempts:
        attempts += 1
        word_to_replace = random.choice(replaceable_tokens)
        synonyms = get_synonyms(word_to_replace.lemma_, word_to_replace)
        if not synonyms:
            continue
        if word_to_replace.pos_ == 'NOUN':
            synonym_lemma = synonyms[0]
            original_gender = word_to_replace.morph.get("Gender", [None])[0]
            new_gender = get_gender(synonym_lemma)
            if original_gender and new_gender and original_gender != new_gender:
                new_tokens = []
                for token in doc:
                    if token.dep_ == 'det' and token.head == word_to_replace:
                        new_tokens.append(
                            inflect_article(token.text, new_gender))
                    elif token.dep_ == 'amod' and token.head == word_to_replace:
                        inflected_adj = inflect_adjective(
                            token.lemma_, new_gender)
                        if token.morph.get("Number") == ["Plur"]:
                            new_tokens.append(pluralize_noun(inflected_adj))
                        else:
                            new_tokens.append(inflected_adj)
                    elif token == word_to_replace:
                        if word_to_replace.morph.get("Number") == ["Plur"]:
                            new_tokens.append(pluralize_noun(synonym_lemma))
                        else:
                            new_tokens.append(synonym_lemma)
                    else:
                        new_tokens.append(token.text)
                new_sentence = " ".join(new_tokens).replace(
                    " ,", ",").replace(" .", ".").replace(" ?", "?")
                augmented_sentences.add(new_sentence)
                continue
        synonym_lemma = synonyms[0]
        inflected_synonym = synonym_lemma
        if word_to_replace.pos_ == 'VERB':
            inflected_synonym = conjugate_verb(synonym_lemma, word_to_replace)
        elif word_to_replace.pos_ in ['NOUN', 'ADJ']:
            if word_to_replace.morph.get("Number") == ["Plur"]:
                inflected_synonym = pluralize_noun(synonym_lemma)
        if inflected_synonym != synonym_lemma or word_to_replace.pos_ != 'VERB':
            new_sentence = original_sentence.replace(
                word_to_replace.text, inflected_synonym, 1)
            if new_sentence != original_sentence:
                augmented_sentences.add(new_sentence)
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
    
    print("\n--- Starting Synonym Augmentation ---")
    
    for _, row in tqdm(full_df.iterrows(), total=len(full_df), unit="row"):
        original_q = row['Question']
        
        candidates = synonym_replacement(
            original_q, num_variations=NUM_CANDIDATES_TO_GENERATE)

        new_q = original_q

        if candidates:
            scored_variations = [(score_sentence(var), var) for var in candidates]
            
            unique_variations = [
                (score, var) for score, var in scored_variations
                if unidecode(var.lower()) != unidecode(original_q.lower())
            ]

            if unique_variations:
                unique_variations.sort(key=lambda x: x[0], reverse=True)
                new_q = unique_variations[0][1]

        new_row_data = {
            'Question': new_q,                 # The NEW question (for training)
            'Original_Question': original_q,   # Saved for reference
            'SQL_Query': row['SQL_Query'],
            'Difficulty': row['Difficulty'],
            'Is_Geospacial': row['Is_Geospacial']
        }
        
        augmented_rows.append(new_row_data)

    augmented_df = pd.DataFrame(augmented_rows)
    
    abs_output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), output_file))
    os.makedirs(os.path.dirname(abs_output_path), exist_ok=True)
    
    augmented_df.to_csv(abs_output_path, index=False)
    
    print(f"Processing Complete!")
    print(f"Saved to: {abs_output_path}")
    
    changed = sum(augmented_df['Question'] != augmented_df['Original_Question'])
    print(f"Variation Rate: {changed}/{len(augmented_df)} ({changed/len(augmented_df):.1%})")

if __name__ == "__main__":
    process_files(INPUT_FILES, OUTPUT_FILE)