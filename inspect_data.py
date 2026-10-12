from datasets import load_dataset

# Încarcă dataset-ul
dataset = load_dataset("ahmed-masry/ChartQAPro")

# Filtrează doar exemplele care au un Paragraph valid (care nu e gol sau None)
valid_rows = dataset['test'].filter(lambda x: x['Paragraph'] is not None and str(x['Paragraph']).strip() != "")

print(f"Total exemple cu Paragraph valid: {len(valid_rows)}")

# Afișează primele 30 dintre acestea
for i in range(min(30, len(valid_rows))):
    print(f"\n--- Exemplul valid {i+1} ---")
    print(f"Question: {valid_rows[i]['Question']}")
    print(f"Answer: {valid_rows[i]['Answer']}")
    print(f"Paragraph: {valid_rows[i]['Paragraph']}")