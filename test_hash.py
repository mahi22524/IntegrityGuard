from src.core.hash_engine import calculate_hash

file_path = input("Enter file path: ")

print("\nSHA-256 Hash:")
print(calculate_hash(file_path))