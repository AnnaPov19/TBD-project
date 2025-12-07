import os
import subprocess
import pandas as pd
import glob
from datetime import datetime

# -------------------------
# CONFIG
# -------------------------

REPO_URL = "https://github.com/umbrae/reddit-top-2.5-million.git"
LOCAL_REPO = "reddit-top-2.5-million"
RAW_BUCKET = "gs://reddit-data-project/raw/"
CLEAN_BUCKET = "gs://reddit-data-project/clean/"

# -------------------------
# 1. Clone GitHub repo (if not exists)
# -------------------------

if not os.path.isdir(LOCAL_REPO):
  print("Cloning dataset repo...")
  subprocess.run(["git", "clone", REPO_URL])
else:
  print("Repo already exists – skipping clone.")

# -------------------------
# 2. Upload RAW CSV files to Google Cloud Storage
# -------------------------

print("Uploading RAW CSV files to GCS...")

csv_files = glob.glob(f"{LOCAL_REPO}/data/*.csv")
subprocess.run(["gsutil", "-m", "cp", f"{LOCAL_REPO}/data/*.csv", RAW_BUCKET])

print(f"Uploaded {len(csv_files)} raw files to {RAW_BUCKET}")

# -------------------------
# 3. Read all CSV files into a single DataFrame
# -------------------------

print("Reading CSV files in pandas...")

dfs = []
for f in csv_files:
  try:
    df = pd.read_csv(f)
    df["source_file"] = os.path.basename(f)
    dfs.append(df)
  except Exception as e:
    print(f"Error reading {f}: {e}")
    data = pd.concat(dfs, ignore_index=True)

print(f"Combined dataset shape: {data.shape}")

# -------------------------
# 4. Basic cleaning
# -------------------------


print("Cleaning data...")

# Drop rows missing critical fields
data = data.dropna(subset=["title", "score"])


# Convert timestamp (Unix → datetime)
data["created_utc"] = pd.to_datetime(data["created_utc"], unit="s", errors="coerce")


# Drop corrupted timestamps
data = data.dropna(subset=["created_utc"])

# Drop duplicates
data = data.drop_duplicates()


# Basic title cleanup
data["title"] = data["title"].astype(str).str.strip()

print(f"Dataset after cleaning: {data.shape}")


# -------------------------
# 5. Save cleaned data as Parquet
# -------------------------

clean_file = "reddit_clean.parquet"
data.to_parquet(clean_file, index=False)
print(f"Saved cleaned dataset locally → {clean_file}")


# -------------------------
# 6. Upload cleaned dataset to GCS
# -------------------------
print("Uploading cleaned dataset to GCS...")
subprocess.run(["gsutil", "cp", clean_file, CLEAN_BUCKET])
print(f"Upload complete → {CLEAN_BUCKET}{clean_file}")
print("\n===== DONE: O1 COMPLETED SUCCESSFULLY =====")
