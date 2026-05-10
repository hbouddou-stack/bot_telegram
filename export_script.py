import csv
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from data.mock_data import QUESTIONS_OFFICIELLES, COURSES_BY_SUBJECT, SUBJECTS

rows = []
for q in QUESTIONS_OFFICIELLES:
    subj = q['subject']
    cn = q['course_number']
    cname = "Unknown"
    for c in COURSES_BY_SUBJECT.get(subj, []):
        if c['course_number'] == cn:
            cname = c['name']
            break
            
    rows.append({
        'id': q['id'],
        'subject': subj,
        'course_number': cn,
        'course_name': cname,
        'question': q['question'],
        'choice_A': q['choices']['A'],
        'choice_B': q['choices']['B'],
        'choice_C': q.get('choices', {}).get('C', ''),
        'choice_D': q.get('choices', {}).get('D', ''),
        'correct': q['correct'],
        'explanation': q.get('explanation', '')
    })

csv_file = os.path.join(os.path.dirname(__file__), 'data', 'questions.csv')
with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=[
        'id', 'subject', 'course_number', 'course_name', 'question', 
        'choice_A', 'choice_B', 'choice_C', 'choice_D', 'correct', 'explanation'
    ])
    writer.writeheader()
    writer.writerows(rows)

print("Export done")
