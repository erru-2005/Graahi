import json
import os

def cleanup_embeddings():
    fac_file = "database/Faculty_data.json"
    emb_file = "database/embeddings/deepface_embeddings.json"
    
    if not os.path.exists(fac_file) or not os.path.exists(emb_file):
        print("Files not found.")
        return

    with open(fac_file, "r") as f:
        faculties = json.load(f)
    
    with open(emb_file, "r") as f:
        embeddings = json.load(f)

    # 1. Remove orphaned embeddings (IDs not in Faculty_data)
    initial_count = len(embeddings)
    clean_embeddings = {k: v for k, v in embeddings.items() if k in faculties}
    orphans_removed = initial_count - len(clean_embeddings)
    
    # 2. Remove name duplicates (keep only one per name, preferably the one matching the current ID)
    # Actually, if we keep only IDs in Faculty_data, we are mostly okay.
    # But if there are still name duplicates within Faculty_data?
    names_seen = {}
    final_embeddings = {}
    
    # Sort by ID to be consistent (e.g., keep the latest ID if there are duplicates)
    for fid in sorted(clean_embeddings.keys(), reverse=True):
        name = clean_embeddings[fid]["name"]
        if name not in names_seen:
            final_embeddings[fid] = clean_embeddings[fid]
            names_seen[name] = fid
        else:
            print(f"Removing duplicate name entry: {name} (ID: {fid}, keeping {names_seen[name]})")

    with open(emb_file, "w") as f:
        json.dump(final_embeddings, f, indent=2)
    
    print(f"Cleanup complete. Orphans removed: {orphans_removed}. Final count: {len(final_embeddings)}")

if __name__ == "__main__":
    cleanup_embeddings()
