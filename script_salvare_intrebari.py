from datasets import load_dataset
import os
import io
import json
from PIL import Image

# 1. Încarcă dataset-ul ChartQAPro
print("Se încarcă dataset-ul ChartQAPro...")
dataset = load_dataset("ahmed-masry/ChartQAPro")

# 2. Creează foldere pe categorii
categories = ['comparatie', 'tendinta', 'calcul', 'altele']
for cat in categories:
    os.makedirs(f"dataset_proiect/{cat}", exist_ok=True)

# Definim cuvinte-cheie pentru clasificare
keywords_comparison = ['higher', 'lower', 'greater', 'maximum', 'minimum', 'compare', 'difference', 'most', 'least']
keywords_trend = ['trend', 'increase', 'decrease', 'grow', 'fall', 'over time', 'from year', 'between']
keywords_calculation = ['total', 'sum', 'average', 'calculate', 'ratio', 'percentage', 'how much']

# 3. Filtrează doar rândurile care au un Paragraph/Context valid
valid_rows = dataset['test'].filter(
    lambda x: x['Paragraph'] is not None and str(x['Paragraph']).strip() != ""
)

print(f"Total rânduri valide găsite în dataset: {len(valid_rows)}")

counts = {cat: 0 for cat in categories}
target_per_category = 15 

selected_data = []

# 4. Parcurge dataset-ul și extrage datele
for row in valid_rows:
    # Gestionare sigură: Question poate fi listă sau string
    raw_q = row['Question']
    if isinstance(raw_q, list):
        q = raw_q[0].lower() if len(raw_q) > 0 else ""
        question_text = raw_q[0] if len(raw_q) > 0 else ""
    else:
        q = str(raw_q).lower()
        question_text = str(raw_q)

    # Gestionare sigură pentru Answer
    raw_ans = row['Answer']
    if isinstance(raw_ans, list):
        answer_text = raw_ans[0] if len(raw_ans) > 0 else ""
    else:
        answer_text = str(raw_ans)

    # Clasificare simplă bazată pe cuvinte-cheie
    assigned_cat = 'altele'
    if any(kw in q for kw in keywords_comparison) and counts['comparatie'] < target_per_category:
        assigned_cat = 'comparatie'
    elif any(kw in q for kw in keywords_trend) and counts['tendinta'] < target_per_category:
        assigned_cat = 'tendinta'
    elif any(kw in q for kw in keywords_calculation) and counts['calcul'] < target_per_category:
        assigned_cat = 'calcul'
    
    if assigned_cat != 'altele' and counts[assigned_cat] < target_per_category:
        counts[assigned_cat] += 1
        idx = counts[assigned_cat]
        
        img_data = row['image']
        img_path = f"dataset_proiect/{assigned_cat}/chart_{idx}.png"
        
        try:
            if isinstance(img_data, dict) and 'bytes' in img_data:
                image = Image.open(io.BytesIO(img_data['bytes']))
                image.save(img_path)
            elif isinstance(img_data, bytes):
                image = Image.open(io.BytesIO(img_data))
                image.save(img_path)
            else:
                img_data.save(img_path)
        except Exception as e:
            print(f"Erore la salvarea imaginii {img_path}: {e}")
            continue

        selected_data.append({
            'id': f"{assigned_cat}_{idx}",
            'path': img_path,
            'category': assigned_cat,
            'question': question_text,
            'answer': answer_text,
            'context': row['Paragraph']
        })

    if all(counts[cat] >= target_per_category for cat in ['comparatie', 'tendinta', 'calcul']):
        break

# 5. Salvează metadatele în JSON
metadata_filename = "metadata_proiect.json"
with open(metadata_filename, "w", encoding="utf-8") as f:
    json.dump(selected_data, f, ensure_ascii=False, indent=4)

print("\n--- Proces încheiat cu succes! ---")
for cat in ['comparatie', 'tendinta', 'calcul']:
    print(f"Categorie '{cat}': {counts[cat]} grafice salvate.")
print(f"Total exemple colectate: {len(selected_data)}")
print(f"Toate metadatele au fost salvate în: {metadata_filename}")