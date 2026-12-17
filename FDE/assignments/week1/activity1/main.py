import uuid
import csv

from fastapi import FastAPI, HTTPException, Response, status, Depends
from pathlib import Path
from pydantic import BaseModel, EmailStr, Field
from typing import Literal

app = FastAPI()

CSV_FILE = "enrollments.csv"
CSV_HEADERS = [
    "enrollment_id",
    "student_name",
    "email",
    "course",
    "fee_paid",
    "status",
]

def read_csv(file_path):
    """
    Reads a CSV file and returns its content as a list of dictionaries.
    
    :param file_path: Path to the CSV file
    :return: List of dictionaries representing the CSV rows
    """
    import csv
    
    data = []
    try:
        with open(file_path, mode='r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                data.append(row)
    except FileNotFoundError:
        print(f"Error: The file {file_path} was not found.")    
    return data

def write_csv(file_path: str, data: list[dict]):
    with open(file_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(data)

class EnrollmentFilterParams(BaseModel):
    course: str | None = Field(default=None, min_length=1, description="Filter by exact course name")
    status: Literal["Active", "Completed", "Dropped"] | None = Field(
        default=None, description="Filter by enrollment status"
    )
    search: str | None = Field(
        default=None, min_length=1, description="Case-insensitive partial match on student_name"
    )

class EnrollmentCreate(BaseModel):
    student_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    course: str = Field(min_length=1)
    fee_paid: float = Field(ge=0)

class EnrollmentUpdate(BaseModel):
    student_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    course: str = Field(min_length=1)
    fee_paid: float = Field(ge=0)
    status: Literal["Active", "Completed", "Dropped"]

class EnrollmentPatch(BaseModel):
    student_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    course: str | None = Field(default=None, min_length=1)
    fee_paid: float | None = Field(default=None, ge=0)
    status: Literal["Active", "Completed", "Dropped"] | None = None

class EnrollmentOut(BaseModel):
    enrollment_id: str
    student_name: str
    email: EmailStr
    course: str
    fee_paid: float
    status: Literal["Active", "Completed", "Dropped"] = "Active"

@app.get("/enrollments")
def get_all_enrollments(filter_params: EnrollmentFilterParams = Depends()):
    enrollments = read_csv(CSV_FILE)
    
    # Apply filters
    if filter_params.course:
        enrollments = [enrollment for enrollment in enrollments if enrollment["course"] == filter_params.course]
    if filter_params.status:
        enrollments = [enrollment for enrollment in enrollments if enrollment["status"] == filter_params.status]
    if filter_params.search:
        enrollments = [enrollment for enrollment in enrollments if filter_params.search.lower() in enrollment["student_name"].lower()]

    return enrollments  # Convert the list of dictionaries to JSON format for the API response


@app.get("/enrollments/{enrollment_id}")
def get_enrollment_by_id(enrollment_id: str):
    enrollments = read_csv(CSV_FILE)
    for enrollment in enrollments:
        if enrollment["enrollment_id"] == enrollment_id:
            return enrollment
        
    # Raise 404 if the resulting list is empty
    if not enrollments:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No enrollments found matching the given criteria."
        )

    return enrollments

@app.post("/enrollments", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED)
def create_enrollment(enrollment: EnrollmentCreate):
    enrollments = read_csv(CSV_FILE)
    # Check for duplicate email (case-insensitive)
    if any(e.get("email", "").lower() == enrollment.email.lower() for e in enrollments):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An enrollment with email '{enrollment.email}' already exists.",
        )

    # Build complete record in exact header order
    new_record = EnrollmentOut(
        enrollment_id=str(uuid.uuid4()),
        student_name=enrollment.student_name,
        email=enrollment.email,
        course=enrollment.course,
        fee_paid=enrollment.fee_paid,
        status="Active",
    )

    record_dict = new_record.model_dump()
    enrollments.append(record_dict)
    write_csv(CSV_FILE, enrollments)

    return record_dict

@app.put("/enrollments/{enrollment_id}", response_model=EnrollmentOut, status_code=status.HTTP_200_OK)
def update_enrollment(enrollment_id: str, updated_enrollment: EnrollmentCreate):
    enrollments = read_csv(CSV_FILE)
    for index, enrollment in enumerate(enrollments):
        if enrollment["enrollment_id"] == enrollment_id:
            # Build complete record in exact header order
            updated_record = EnrollmentOut(
                enrollment_id=enrollment_id,
                student_name=updated_enrollment.student_name,
                email=updated_enrollment.email,
                course=updated_enrollment.course,
                fee_paid=updated_enrollment.fee_paid,
                status=enrollment.get("status", "Active"),
            )
            enrollments[index] = updated_record.model_dump()
            write_csv(CSV_FILE, enrollments)
            return updated_record.model_dump()
    raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Enrollment with ID '{enrollment_id}' not found.",
        )

@app.patch("/enrollments/{enrollment_id}")
def partially_update_enrollment(enrollment_id: str, updated_fields: EnrollmentPatch):
    enrollments = read_csv(CSV_FILE)
    target_index = next(
        (i for i, e in enumerate(enrollments) if e["enrollment_id"] == enrollment_id),
        None,
    )

    if target_index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Enrollment with ID '{enrollment_id}' not found.",
        )

    # Extract ONLY the fields explicitly sent in the JSON request body
    updates = updated_fields.model_dump(exclude_unset=True)

    # Reject explicit null values if fields are non-nullable in your schema
    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provided fields cannot be null.",
        )

    # Enforce duplicate email rule if email is being updated
    if "email" in updates:
        email_taken = any(
            e["enrollment_id"] != enrollment_id
            and e.get("email", "").lower() == updates["email"].lower()
            for e in enrollments
        )
        if email_taken:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Another enrollment already uses email '{updates['email']}'.",
            )

    # Merge existing record with supplied updates and validate final structure
    merged_data = {**enrollments[target_index], **updates}
    updated_record = EnrollmentOut(**merged_data)

    record_dict = updated_record.model_dump()
    enrollments[target_index] = record_dict
    write_csv(CSV_FILE, enrollments)

    return record_dict

@app.delete("/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT,)
def delete_enrollment(enrollment_id: str):
    enrollments = read_csv(CSV_FILE)

    for index, enrollment in enumerate(enrollments):
        if enrollment["enrollment_id"] == enrollment_id:
            enrollments.pop(index)
            write_csv(CSV_FILE, enrollments)
            return Response(status_code=status.HTTP_204_NO_CONTENT)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Enrollment with ID '{enrollment_id}' not found.",
    )