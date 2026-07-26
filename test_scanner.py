from src.core.scanner import register_file, scan_file

file_path = input("Enter file path: ")

print("\nRegistering file...")
register_file(file_path)

print("\nScanning file...")
scan_file(file_path)