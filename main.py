from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, computed_field
from typing import List, Optional
import json
from datetime import date
import os

app = FastAPI()

DATA_FILE = "data.json"

# ---------- Utility Functions ----------

def read_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as file:
        data = json.load(file)
    if isinstance(data, list):
        # Convert list to dict if initial data is list
        data = {str(item['id']): {k: v for k, v in item.items() if k != 'id'} for item in data}
    return data

def write_data(data):
    with open(DATA_FILE, "w") as file:
        json.dump(data, file, indent=4)

# ---------- Models ----------

class StudentCreate(BaseModel):
    name: str
    roll: int
    department: str
    date_of_birth: date

class StudentUpdate(BaseModel):
    name: Optional[str] = None
    roll: Optional[int] = None
    department: Optional[str] = None
    date_of_birth: Optional[date] = None

class StudentResponse(StudentCreate):
    id: int

    @computed_field
    @property
    def age(self) -> int:
        today = date.today()
        dob = self.date_of_birth
        age = today.year - dob.year
        if today.month < dob.month or (today.month == dob.month and today.day < dob.day):
            age -= 1
        return age

# ---------- Routes ----------

@app.post("/students", response_model=StudentResponse, status_code=201)
def create_student(student: StudentCreate):
    data = read_data()
    if data:
        max_id = max(int(k) for k in data.keys())
        new_id = max_id + 1
    else:
        new_id = 1
    sid = str(new_id)
    data[sid] = student.model_dump(mode='json')
    write_data(data)
    return StudentResponse(id=new_id, **student.model_dump())

@app.get("/students", response_model=List[StudentResponse])
def get_all_students():
    data = read_data()
    students = [StudentResponse(id=int(k), **v) for k, v in data.items()]
    return sorted(students, key=lambda s: s.id)  # Optional: sort by id

@app.get("/students/{student_id}", response_model=StudentResponse)
def get_single_student(student_id: int):
    data = read_data()
    sid = str(student_id)
    if sid not in data:
        raise HTTPException(status_code=404, detail="Student not found")
    return StudentResponse(id=student_id, **data[sid])

@app.put("/students/{student_id}", response_model=StudentResponse)
def update_student(student_id: int, updated_student: StudentUpdate):
    data = read_data()
    sid = str(student_id)
    if sid not in data:
        raise HTTPException(status_code=404, detail="Student not found")
    existing = data[sid]
    updated_fields = updated_student.model_dump(exclude_unset=True)
    existing.update(updated_fields)
    # Validate and serialize
    temp_model = StudentCreate(**existing)
    data[sid] = temp_model.model_dump(mode='json')
    write_data(data)
    return StudentResponse(id=student_id, **existing)

@app.delete("/students/{student_id}", status_code=204)
def delete_student(student_id: int):
    data = read_data()
    sid = str(student_id)
    if sid not in data:
        raise HTTPException(status_code=404, detail="Student not found")
    del data[sid]
    write_data(data)