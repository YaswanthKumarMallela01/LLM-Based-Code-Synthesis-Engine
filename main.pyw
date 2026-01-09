from google.genai import Client
import pandas as pd
import os
import time
import json
from pathlib import Path
import random

BASE_DIR = Path(__file__).resolve().parent

with open(BASE_DIR / "question_requirements.json", "r", encoding="utf-8") as f:
    config = json.load(f)

with open(BASE_DIR / "Program_requirements.json", "r", encoding="utf-8") as r:
    requirements = json.load(r)


question = config["question"]
question_lower = question.lower()
use_inbuilt_dataset = "inbuild" in question_lower or "inbuilt" in question_lower

if use_inbuilt_dataset:
    file_path = ""
    file_name = ""
else:
    default_file_path = "./Salary.csv"
    file_path = config.get("file_path") or default_file_path
    file_name = config.get("file_name") or ""

os.environ["GEMINI_API_KEY"] = requirements.get("API")

Folder_to_Save = requirements.get("Folder_to_Save")
clean_path = None
data_path = file_path
output_file_path = os.path.join(Folder_to_Save, f"solution{random.randint(1, 1000)}.py")
error_log_path = os.path.join(Folder_to_Save, "error_log.txt")

try:
    client = Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt_text = f'''Generate ONLY executable Python code.

STYLE REQUIREMENTS:
- Minimal, silent, procedural
- College-student style: only necessary working code
- No comments
- No explanations
- No markdown
- No extra prints

QUESTION TO SOLVE:
{question}

FILE:
file_name = {file_name}
file_path = {file_path}

FILE CONTEXT:
- If file_name or file_path is provided, the dataset EXISTS AS AN EXTERNAL FILE.
- The dataset MUST be loaded from disk using pandas.read_csv(file_path).
- The dataset MUST NOT be embedded, copied, pasted, hardcoded, or simulated inside the code.

DATA SOURCE RULES (STRICT):
- If the question mentions an in-built dataset (e.g., iris, wine, california housing):
  - Load ONLY via sklearn.datasets
  If question says to use any library you can use that(for inbuilt datasets etc.)
- If file_path is provided:
  - Load ONLY via pandas.read_csv(file_path)
- NEVER inline dataset values
- NEVER use StringIO, io, multiline strings, lists, or dictionaries for data
- NEVER recreate, approximate, or simulate the dataset
- NEVER paste dataset rows into the code
- IF NO DATASET NAME MENTIONED USE ANY import from INBUILT DATASET from sklearn ACCORDING TO QUESTION

DATA HANDLING:
- Use pandas for data handling
- Handle missing values using simple column-wise methods. Handle missing value simultaniously(column to column)
- Do NOT use loops strictly
- Do NOT use inplace=True
- Avoid chained assignment
- Use direct column reassignment
- Do NOT suppress or manage warnings
- Do NOT set random seeds
- Do not use loops strickly, handle missing values individually

ENCODING:
- Encode categorical variables ONLY if required
- Use LabelEncoder
- Do NOT use pandas categorical dtype
- Do NOT use astype('category')
- Do NOT use .cat.codes

MODELING:
- Use scikit-learn ONLY.
- Use default constructors only
- Do NOT specify solvers, kernels, max_iter, or tuning parameters, errors='coerce'
- Implement ONLY the algorithm explicitly asked
- Use train_test_split where applicable

OUTPUT RULES:
- Print ONLY final required metrics:
  - Regression: MSE, RMSE, R2
  - Classification: Accuracy, Confusion Matrix
  - Clustering: Inertia or Silhouette Score
- Do NOT print text labels, explanations, shapes, info()
- Print head(10)

VISUALIZATION:
- Use matplotlib ONLY if explicitly asked
- Do NOT add extra plots

LIBRARIES ALLOWED:
- pandas
- scikit-learn
- matplotlib (only if required)
- numpy only if required for metrics

FINAL ENFORCEMENT:
- If an external file is provided and the dataset is embedded in any form, the output is INVALID.
- Output Python code ONLY and give few important definitions of the keywords that are 
used in the code, give those in comments at the end of the code by giving 30 lines gap Do not give any
comments in the middle of the code.
    '''

    if not use_inbuilt_dataset:
        df = pd.read_csv(data_path)
        df = df.dropna()

        columns = list(df.columns)

        clean_path = os.path.join(Folder_to_Save, "clean_temp.csv")
        df.to_csv(clean_path, index=False)

        with open(clean_path, "rb") as f:
            uploaded_file = client.files.upload(
                file=f,
                config={"mime_type": "text/csv"}
            )

        while uploaded_file.state.name == "PROCESSING":
            time.sleep(2)
            uploaded_file = client.files.get(name=uploaded_file.name)

        if uploaded_file.state.name == "FAILED":
            raise Exception("File upload failed.")

        response = client.models.generate_content(
            model="models/gemini-flash-latest",
            contents=[prompt_text, uploaded_file, columns]
        )

        if os.path.exists(clean_path):
            os.remove(clean_path)

    else:
        response = client.models.generate_content(
            model="models/gemini-flash-latest",
            contents=[prompt_text]
        )

    with open(output_file_path, mode="w", encoding="utf-8") as file:
        file.write(response.text)

    if clean_path and os.path.exists(clean_path):
        os.remove(clean_path)

except Exception as e:
    with open(error_log_path, "w") as log:
        log.write(str(e))
