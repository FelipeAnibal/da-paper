import spacy
import random
import nltk
import inflect
import torch
from tqdm import tqdm
from nltk.corpus import wordnet as wn
from transformers import pipeline, AutoTokenizer, AutoModelForMaskedLM

# --- Download/Load Models & Tools ---
try:
    wn.synsets("test", lang="eng")
except nltk.downloader.DownloadError:
    print("Downloading NLTK data...")
    nltk.download('wordnet')
    nltk.download('omw-1.4')

print("\nLoading models...")
try:
    nlp = spacy.load("en_core_web_lg")
except OSError:
    print("SpaCy model 'en_core_web_lg' not found. Please run: python -m spacy download en_core_web_lg")
    exit()

# Initialize translation pipelines
print("Loading translation models...")
pt_to_en_translator = pipeline('text2text-generation', model='unicamp-dl/translation-pt-en-t5')
en_to_pt_translator = pipeline('text2text-generation', model='unicamp-dl/translation-en-pt-t5')

# --- Initialize the English RoBERTa Scorer ---
print("Loading English scoring model...")
scorer_tokenizer = AutoTokenizer.from_pretrained('roberta-base')
scorer_model = AutoModelForMaskedLM.from_pretrained('roberta-base')
scorer_model.eval()

p = inflect.engine()
print("Models loaded successfully!")


# --- Helper Functions ---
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

def synonym_replacement_en(sentence, num_variations=3):
    """Generates multiple augmented English sentences."""
    doc = nlp(sentence)
    augmented_sentences = set()
    
    replaceable_tokens = [t for t in doc if t.pos_ in ['NOUN', 'VERB', 'ADJ'] and not t.is_stop and t.has_vector]
    if not replaceable_tokens:
        return []

    for _ in range(len(replaceable_tokens) * 2):
        if len(augmented_sentences) >= num_variations: break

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

def score_sentence_en(sentence):
    """Scores an English sentence using RoBERTa. Higher score is better."""
    with torch.no_grad():
        tensor_input = scorer_tokenizer.encode(sentence, add_special_tokens=True, return_tensors='pt')
        outputs = scorer_model(tensor_input, labels=tensor_input)
        loss = outputs.loss
        return -loss.item()

# --- Main Execution Logic for Testing ---
if __name__ == "__main__":
    
    sentences_to_test = [
        "Qual o número total de bibliotecas públicas registradas no estado de Santa Catarina?",
        "Liste as escolas no estado do Amazonas que possuem quadra de esportes coberta.",
        "Quantas escolas de educação infantil existem no Distrito Federal?"
    ]

    for sentence in sentences_to_test:
        print(f"\n" + "="*80)
        print(f"ORIGINAL (PT): {sentence}")
        print("."*80)
        
        try:
            # 1. Translate PT -> EN
            translated_en = pt_to_en_translator(sentence)[0]['generated_text']
            print(f"TRANSLATED (EN): {translated_en}\n")
            
            # 2. Generate multiple English candidates
            english_variations = synonym_replacement_en(translated_en, num_variations=5)
            
            if not english_variations:
                print("Could not generate unique English variations.")
                continue

            # 3. Score and rank the English candidates
            print("--- Scoring and Selecting Best English Candidate ---")
            scored_candidates = []
            for en_var in english_variations:
                score = score_sentence_en(en_var)
                scored_candidates.append((score, en_var))

            scored_candidates.sort(key=lambda x: x[0], reverse=True)
            
            # 4. Select the single best English sentence
            best_english_variation = scored_candidates[0][1]
            best_english_score = scored_candidates[0][0]

            print(f"BEST (EN): Score: {best_english_score:.4f} | {best_english_variation}")
            
            # 5. Back-translate only the best candidate
            back_translated_pt = en_to_pt_translator(best_english_variation)[0]['generated_text']
            print(f"FINAL (PT): {back_translated_pt}")

        except Exception as e:
            print(f"\nAn error occurred during processing: {e}")
        
        print("="*80)