import csv
import os

SUBJECTS = {
    "fiqh": "الفقه",
    "sira": "السيرة النبوية",
    "nahw": "النحو",
    "tajweed": "التجويد",
    "aqeeda": "التوحيد والعقيدة",
}

QUESTIONS_OFFICIELLES = []
COURSES = []
COURSES_BY_SUBJECT = {}
COURSE_BY_NUMBER = {}

def load_data():
    QUESTIONS_OFFICIELLES.clear()
    COURSES.clear()
    COURSES_BY_SUBJECT.clear()
    COURSE_BY_NUMBER.clear()
    
    csv_file = os.path.join(os.path.dirname(__file__), 'questions.csv')
    if not os.path.exists(csv_file):
        print(f"CSV file not found: {csv_file}")
        return
        
    courses_seen = set()
    
    with open(csv_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                if not row.get('id'):
                    continue
                q_id = int(row['id'])
                c_num = int(row['course_number'])
                subj = row['subject']
                
                choices = {}
                if row.get('choice_A'): choices['A'] = row['choice_A']
                if row.get('choice_B'): choices['B'] = row['choice_B']
                if row.get('choice_C'): choices['C'] = row['choice_C']
                if row.get('choice_D'): choices['D'] = row['choice_D']
                
                q = {
                    "id": q_id,
                    "course_number": c_num,
                    "subject": subj,
                    "question": row['question'],
                    "choices": choices,
                    "correct": row['correct'],
                    "explanation": row.get('explanation', '')
                }
                QUESTIONS_OFFICIELLES.append(q)
                
                if c_num not in courses_seen:
                    c = {
                        "course_number": c_num,
                        "subject": subj,
                        "name": row['course_name']
                    }
                    COURSES.append(c)
                    COURSES_BY_SUBJECT.setdefault(subj, []).append(c)
                    COURSE_BY_NUMBER[c_num] = c
                    courses_seen.add(c_num)
                    
            except Exception as e:
                print(f"Error loading row: {row}. {e}")

load_data()
