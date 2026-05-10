import os
import glob

files = glob.glob('**/*.py', recursive=True)
for file in files:
    if file.endswith('mock_data.py') or file.endswith('export_script.py'):
        continue
    try:
        with open(file, 'r', encoding='utf-8') as f:
            content = f.read()
        if 'data.data_manager' in content:
            content = content.replace('data.data_manager', 'data.data_manager')
            with open(file, 'w', encoding='utf-8') as f:
                f.write(content)
    except Exception as e:
        print(f"Error on {file}: {e}")
print("Replaced!")
