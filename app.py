from fastapi import FastAPI, Request, Form, Depends, HTTPException, File, UploadFile
from contextlib import asynccontextmanager
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os
import json
import cv2
import numpy as np
import base64
from datetime import datetime
from insightface.app import FaceAnalysis
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from faculty_daily_email import process_daily_reports

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    config = load_config()
    schedule_email_job(config.get("email_report_time", "22:00"))
    scheduler.start()
    yield
    # Shutdown logic
    scheduler.shutdown()

app = FastAPI(title="Graahi - Face Recognition Attendance System", lifespan=lifespan)
scheduler = AsyncIOScheduler()

# Initialize InsightFace Model globally for fast performance
try:
    print("🚀 Initializing InsightFace model...")
    face_analyzer = FaceAnalysis(providers=['CPUExecutionProvider'])
    face_analyzer.prepare(ctx_id=0, det_size=(640, 640))
    print("✅ InsightFace model ready at startup!")
except Exception as e:
    print(f"❌ InsightFace initialization failed: {e}")
    face_analyzer = None

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="templates")

# Backup directory for faculty photos
PHOTO_BACKUP_DIR = "static/faculty_photos"
os.makedirs(PHOTO_BACKUP_DIR, exist_ok=True)

# Attendance directory
ATTENDANCE_DIR = "database/attendance"
os.makedirs(ATTENDANCE_DIR, exist_ok=True)

# Configuration File
CONFIG_FILE = "database/config.json"
DEFAULT_CONFIG = {
    "attendance_timeout": 10, 
    "inactivity_timeout": 5,
    "match_threshold": 0.45,
    "min_face_size": 15,
    "internet_alert_interval": 5,
    "email_report_time": "22:00"
}

def load_config():
    config = DEFAULT_CONFIG.copy()
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            try:
                user_config = json.load(f)
                config.update(user_config)
            except: pass
    return config

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    # Restart scheduler job with new time
    schedule_email_job(config.get("email_report_time", "22:00"))

def schedule_email_job(report_time):
    try:
        hour, minute = map(int, report_time.split(':'))
        # Remove existing job if any
        if scheduler.get_job('daily_report'):
            scheduler.remove_job('daily_report')
        
        scheduler.add_job(
            process_daily_reports,
            'cron',
            hour=hour,
            minute=minute,
            id='daily_report'
        )
        print(f"⏰ Daily report scheduled for {report_time}")
    except Exception as e:
        print(f"❌ Error scheduling job: {e}")

# Routes

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    config = load_config()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "internet_alert_interval": config.get("internet_alert_interval", 5)
    })

# Admin Login Route
@app.get("/admin", response_class=HTMLResponse)
async def admin_login(request: Request):
    return templates.TemplateResponse("admin_login.html", {"request": request})

@app.post("/admin", response_class=HTMLResponse)
async def admin_login_post(request: Request, username: str = Form(...), password: str = Form(...)):
    creds = {}
    if os.path.exists("database/admin_credentials.json") and os.path.getsize("database/admin_credentials.json") > 0:
        with open("database/admin_credentials.json", "r") as f:
            try:
                creds = json.load(f)
            except json.JSONDecodeError:
                pass
    
    if username == creds.get("username") and password == creds.get("password"):
        # In a real app, use sessions/JWT. For now, simple redirect.
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    else:
        return templates.TemplateResponse("admin_login.html", {"request": request, "error": "Invalid credentials"})

@app.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    config = load_config()
    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request, 
        "config": config
    })

@app.post("/admin/update-config")
async def update_config(
    timeout: int = Form(...), 
    inactivity_timeout: int = Form(...),
    match_threshold: float = Form(...),
    min_face_size: int = Form(...),
    internet_alert_interval: int = Form(...),
    email_report_time: str = Form(...)
):
    config = load_config()
    config["attendance_timeout"] = timeout
    config["inactivity_timeout"] = inactivity_timeout
    config["match_threshold"] = match_threshold
    config["min_face_size"] = min_face_size
    config["internet_alert_interval"] = internet_alert_interval
    config["email_report_time"] = email_report_time
    save_config(config)
    return RedirectResponse(url="/admin/dashboard?success=config", status_code=303)

@app.get("/admin/register-faculty", response_class=HTMLResponse)
async def register_faculty(request: Request):
    faculty_file = "database/Faculty_data.json"
    departments = set()
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try:
                data = json.load(f)
                for item in data.values():
                    dept = item.get("department")
                    if dept:
                        departments.add(dept)
            except:
                pass
    
    return templates.TemplateResponse("register_faculty.html", {
        "request": request, 
        "departments": sorted(list(departments))
    })

@app.get("/admin/check-faculty/{fac_id}")
async def check_faculty_id(fac_id: str):
    faculty_file = "database/Faculty_data.json"
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try:
                faculties = json.load(f)
                search_id = fac_id.strip().upper()
                if search_id in faculties:
                    return {"exists": True, "actual_id": search_id}
            except: pass
    return {"exists": False}

@app.post("/admin/register-faculty")
async def register_faculty_post(
    request: Request,
    fac_id: str = Form(...),
    fac_name: str = Form(...),
    department: str = Form(...),
    other_department: str = Form(None),
    designation: str = Form("Asst. Professor"),
    category: str = Form("Teaching Faculty"),
    email: str = Form(None),
    image_data: str = Form(None),  # Base64 from camera
    image_file: UploadFile = File(None) # File from drive
):
    actual_dept = other_department if department == "Other" else department
    fac_id_clean = fac_id.strip().upper()
    
    # Check if Faculty ID already exists
    faculty_file = "database/Faculty_data.json"
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try: 
                faculties = json.load(f)
                if fac_id_clean in faculties:
                    return JSONResponse({"success": False, "error": f"Faculty ID {fac_id_clean} already registered!"}, status_code=400)
            except: 
                pass

    # Process Image to get Embedding
    embedding = None
    confidence = 0.0
    
    try:
        img_np = None
        if image_file and image_file.filename:
            # Read from uploaded file
            contents = await image_file.read()
            nparr = np.frombuffer(contents, np.uint8)
            img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        elif image_data:
            # Read from base64 string
            header, encoded = image_data.split(",", 1)
            data = base64.b64decode(encoded)
            nparr = np.frombuffer(data, np.uint8)
            img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
        if img_np is not None:
            if face_analyzer is None:
                return JSONResponse({"success": False, "error": "Face model not initialized"}, status_code=500)
                
            faces = face_analyzer.get(img_np)
            if not faces:
                return JSONResponse({"success": False, "error": "No face detected in image. Please try again."}, status_code=400)
            
            # Take the largest face if multiple
            face = max(faces, key=lambda x: (x.bbox[2]-x.bbox[0]) * (x.bbox[3]-x.bbox[1]))
            embedding = face.embedding.tolist()
            confidence = float(face.det_score)
            
            # Backup Photo Save
            photo_path = os.path.join(PHOTO_BACKUP_DIR, f"{fac_id_clean}.jpg")
            cv2.imwrite(photo_path, img_np)
        else:
            return JSONResponse({"success": False, "error": "No image provided"}, status_code=400)
            
    except Exception as e:
        return JSONResponse({"success": False, "error": f"Image processing failed: {str(e)}"}, status_code=500)

    # Save Faculty Data
    faculty_file = "database/Faculty_data.json"
    faculties = {}
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try: faculties = json.load(f)
            except: pass
    
    # Standardize ID to Upper
    faculties[fac_id_clean] = {
        "name": fac_name,
        "department": actual_dept,
        "designation": designation,
        "category": category,
        "email": email
    }
    
    with open(faculty_file, "w") as f:
        json.dump(faculties, f, indent=2)
        
    # Save Embedding Data
    emb_file = "database/embeddings/deepface_embeddings.json"
    embeddings_data = {}
    if os.path.exists(emb_file) and os.path.getsize(emb_file) > 0:
        with open(emb_file, "r") as f:
            try: embeddings_data = json.load(f)
            except: pass
            
    # Remove any existing entries with the same name to prevent duplicates
    keys_to_delete = [k for k, v in embeddings_data.items() if v.get("name") == fac_name]
    for k in keys_to_delete:
        del embeddings_data[k]
        # Also cleanup old backup photo
        old_photo = os.path.join(PHOTO_BACKUP_DIR, f"{k}.jpg")
        if os.path.exists(old_photo):
            os.remove(old_photo)

    embedding_entry = {
        "vector": embedding,
        "timestamp": cv2.getTickCount(),
        "confidence": confidence,
        "uniqueness": 1.0
    }
    
    embeddings_data[fac_id_clean] = {
        "name": fac_name,
        "embeddings": [embedding_entry],
        "registration_date": cv2.getTickCount()
    }
    
    with open(emb_file, "w") as f:
        json.dump(embeddings_data, f, indent=2)
        
    return JSONResponse({
        "success": True, 
        "message": "Faculty registered and trained successfully!",
        "confidence": round(confidence * 100, 2)
    })

@app.get("/admin/list-faculty", response_class=HTMLResponse)
async def list_faculty(request: Request):
    # Load Faculty Data
    faculty_file = "database/Faculty_data.json"
    embeddings_file = "database/embeddings/deepface_embeddings.json"
    
    faculties_data = {}
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        try:
            with open(faculty_file, "r") as f:
                faculties_data = json.load(f)
        except json.JSONDecodeError:
            pass
            
    embeddings_data = {}
    if os.path.exists(embeddings_file) and os.path.getsize(embeddings_file) > 0:
        try:
            with open(embeddings_file, "r") as f:
                embeddings_data = json.load(f)
        except json.JSONDecodeError:
            pass
            
    # Prepare faculty list for display
    faculties_list = []
    for fac_id, info in faculties_data.items():
        # Try to find confidence in embeddings
        # We might need to match by ID or Name. 
        # Checking if fac_id exists in embeddings_data
        confidence = "NA"
        if fac_id in embeddings_data:
            embeddings = embeddings_data[fac_id].get("embeddings", [])
            if embeddings:
                confidence = embeddings[0].get("confidence", "NA")
        else:
            # Fallback: check by name (optional, but might be useful)
            for emb_id, emb_info in embeddings_data.items():
                if emb_info.get("name") == info.get("name"):
                    embeddings = emb_info.get("embeddings", [])
                    if embeddings:
                        confidence = embeddings[0].get("confidence", "NA")
                    break
        
        faculties_list.append({
            "id": fac_id,
            "name": info.get("name"),
            "department": info.get("department"),
            "category": info.get("category"),
            "designation": info.get("designation"),
            "confidence": confidence,
            "status": "Active" # Assuming active for now
        })
        
    return templates.TemplateResponse("list_faculty.html", {"request": request, "faculties": faculties_list})

@app.get("/admin/edit-faculty/{fac_id}", response_class=HTMLResponse)
async def edit_faculty(request: Request, fac_id: str):
    faculty_file = "database/Faculty_data.json"
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try:
                faculties = json.load(f)
            except json.JSONDecodeError:
                faculties = {}
            
            faculty = faculties.get(fac_id)
            if faculty:
                faculty["id"] = fac_id
                return templates.TemplateResponse("edit_faculty.html", {"request": request, "faculty": faculty})
    
    return RedirectResponse(url="/admin/list-faculty")

@app.post("/admin/edit-faculty/{fac_id}")
async def edit_faculty_post(
    request: Request, 
    fac_id: str,
    name: str = Form(...),
    department: str = Form(...),
    designation: str = Form(...),
    category: str = Form(...),
    email: str = Form(None),
    image_data: str = Form(None),
    image_file: UploadFile = File(None)
):
    fac_id_clean = fac_id.strip().upper()
    faculty_file = "database/Faculty_data.json"
    emb_file = "database/embeddings/deepface_embeddings.json"
    
    faculties = {}
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try: faculties = json.load(f)
            except: pass
    
    if fac_id_clean not in faculties:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest" or "image" in str(request.headers.get("accept")):
             return JSONResponse({"success": False, "error": "Faculty not found"}, status_code=404)
        return RedirectResponse(url="/admin/list-faculty")

    # Update Basic Info
    faculties[fac_id_clean].update({
        "name": name,
        "department": department,
        "designation": designation,
        "category": category,
        "email": email
    })
    
    with open(faculty_file, "w") as f:
        json.dump(faculties, f, indent=2)

    # Process Image if provided
    embedding = None
    confidence = 0.0
    if image_data or (image_file and image_file.filename):
        try:
            img_np = None
            if image_file and image_file.filename:
                contents = await image_file.read()
                nparr = np.frombuffer(contents, np.uint8)
                img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            elif image_data:
                header, encoded = image_data.split(",", 1)
                data = base64.b64decode(encoded)
                nparr = np.frombuffer(data, np.uint8)
                img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
            if img_np is not None:
                if face_analyzer:
                    faces = face_analyzer.get(img_np)
                    if faces:
                        face = max(faces, key=lambda x: (x.bbox[2]-x.bbox[0]) * (x.bbox[3]-x.bbox[1]))
                        embedding = face.embedding.tolist()
                        confidence = float(face.det_score)
                        
                        # Backup Photo Save
                        photo_path = os.path.join(PHOTO_BACKUP_DIR, f"{fac_id_clean}.jpg")
                        cv2.imwrite(photo_path, img_np)
                        
                        # Save New Embedding
                        embeddings_data = {}
                        if os.path.exists(emb_file) and os.path.getsize(emb_file) > 0:
                            with open(emb_file, "r") as f:
                                try: embeddings_data = json.load(f)
                                except: pass
                        
                        # Remove any existing entries with the same name to prevent duplicates
                        # (Including the current key if it exists, to refresh it)
                        keys_to_delete = [k for k, v in embeddings_data.items() if v.get("name") == name]
                        for k in keys_to_delete:
                            del embeddings_data[k]
                            # Also cleanup old backup photo
                            old_photo = os.path.join(PHOTO_BACKUP_DIR, f"{k}.jpg")
                            if os.path.exists(old_photo):
                                os.remove(old_photo)

                        embedding_entry = {
                            "vector": embedding,
                            "timestamp": cv2.getTickCount(),
                            "confidence": confidence,
                            "uniqueness": 1.0
                        }
                        
                        embeddings_data[fac_id_clean] = {
                            "name": name,
                            "embeddings": [embedding_entry],
                            "registration_date": cv2.getTickCount()
                        }
                        
                        with open(emb_file, "w") as f:
                            json.dump(embeddings_data, f, indent=2)
        except Exception as e:
            print(f"Update embedding failed: {e}")

    # Return JSON if it's an AJAX request (step 2)
    if image_data or (image_file and image_file.filename):
        return JSONResponse({
            "success": True, 
            "message": "Profile and Face Training updated successfully!",
            "confidence": round(confidence * 100, 2)
        })
    
    return RedirectResponse(url="/admin/list-faculty?success=edit", status_code=303)

@app.post("/admin/delete-faculty/{fac_id}")
async def delete_faculty(request: Request, fac_id: str):
    faculty_file = "database/Faculty_data.json"
    emb_file = "database/embeddings/deepface_embeddings.json"
    
    # Delete from Faculty Data
    if os.path.exists(faculty_file) and os.path.getsize(faculty_file) > 0:
        with open(faculty_file, "r") as f:
            try:
                faculties = json.load(f)
                if fac_id in faculties:
                    del faculties[fac_id]
                    with open(faculty_file, "w") as f:
                        json.dump(faculties, f, indent=2)
            except:
                pass

    # Delete from Embeddings
    if os.path.exists(emb_file) and os.path.getsize(emb_file) > 0:
        try:
            with open(emb_file, "r") as f:
                embeddings_data = json.load(f)
            
            # Clean up by ID
            if fac_id in embeddings_data:
                del embeddings_data[fac_id]
                with open(emb_file, "w") as f:
                    json.dump(embeddings_data, f, indent=2)
            else:
                # Cleanup potential duplicates by Name if ID not found (optional but safer)
                # For now, let's stick to ID as it's the unique key
                pass
        except:
            pass

    # Delete Backup Photo
    photo_path = os.path.join(PHOTO_BACKUP_DIR, f"{fac_id}.jpg")
    if os.path.exists(photo_path):
        os.remove(photo_path)
            
    return RedirectResponse(url="/admin/list-faculty?success=delete", status_code=303)

@app.get("/attendance", response_class=HTMLResponse)
async def attendance_page(request: Request):
    config = load_config()
    return templates.TemplateResponse("attendance.html", {
        "request": request,
        "timeout": config.get("attendance_timeout", 10),
        "inactivity_timeout": config.get("inactivity_timeout", 5),
        "internet_alert_interval": config.get("internet_alert_interval", 5)
    })

@app.post("/attendance/identify")
async def identify_face(image_data: str = Form(...)):
    try:
        config = load_config()
        # Decode image
        header, encoded = image_data.split(",", 1)
        data = base64.b64decode(encoded)
        nparr = np.frombuffer(data, np.uint8)
        img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img_np is None or face_analyzer is None:
            return JSONResponse({"success": False, "error": "Model or Image error"}, status_code=500)
            
        faces = face_analyzer.get(img_np)
        if not faces:
            return JSONResponse({"success": False, "error": "No face detected"})
            
        # Get largest face and calculate its size relative to frame
        img_h, img_w = img_np.shape[:2]
        frame_area = img_h * img_w
        
        face = max(faces, key=lambda x: (x.bbox[2]-x.bbox[0]) * (x.bbox[3]-x.bbox[1]))
        face_w = face.bbox[2] - face.bbox[0]
        face_h = face.bbox[3] - face.bbox[1]
        face_area = face_w * face_h
        face_percentage = (face_area / frame_area) * 100
        
        # Check against min_face_size (Distance Filter)
        min_size = config.get("min_face_size", 15)
        if face_percentage < min_size:
            return JSONResponse({"success": False, "error": "Please stand closer to the camera"})

        current_embedding = face.embedding
        
        # Load all embeddings
        emb_file = "database/embeddings/deepface_embeddings.json"
        if not os.path.exists(emb_file):
            return JSONResponse({"success": False, "error": "No registered faculty found"})
            
        with open(emb_file, "r") as f:
            embeddings_data = json.load(f)
            
        best_match_id = None
        best_match_name = None
        best_score = 0.0
        threshold = config.get("match_threshold", 0.45)
        
        for fac_id, data in embeddings_data.items():
            stored_embeddings = data.get("embeddings", [])
            for emb_entry in stored_embeddings:
                stored_vec = np.array(emb_entry["vector"])
                
                # Cosine Similarity
                sim = np.dot(current_embedding, stored_vec) / (np.linalg.norm(current_embedding) * np.linalg.norm(stored_vec))
                if sim > best_score:
                    best_score = sim
                    best_match_id = fac_id
                    best_match_name = data["name"]
        
        if best_score > threshold:
            # Check current status
            date_str = datetime.now().strftime("%d-%m-%Y")
            att_file = os.path.join(ATTENDANCE_DIR, f"{date_str}.json")
            status = "checkin" # Default
            
            if os.path.exists(att_file):
                with open(att_file, "r") as f:
                    attendance = json.load(f)
                
                # Find last entry for this user today
                user_entries = [e for e in attendance if e.get("student_id") == best_match_id]
                if user_entries:
                    last_entry = user_entries[-1]
                    if last_entry.get("checkin") and not last_entry.get("checkout"):
                        status = "checkout"
            
            return JSONResponse({
                "success": True,
                "fac_id": best_match_id,
                "name": best_match_name,
                "status": status,
                "score": round(float(best_score), 2)
            })
        else:
            return JSONResponse({"success": False, "error": "Face not recognized"})
            
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post("/attendance/submit")
async def submit_attendance(
    fac_id: str = Form(...),
    name: str = Form(...),
    action: str = Form(...) # 'checkin' or 'checkout'
):
    try:
        date_str = datetime.now().strftime("%d-%m-%Y")
        att_file = os.path.join(ATTENDANCE_DIR, f"{date_str}.json")
        
        attendance = []
        if os.path.exists(att_file):
            with open(att_file, "r") as f:
                try: attendance = json.load(f)
                except: attendance = []
                
        now_iso = datetime.now().isoformat()
        
        if action == "checkin":
            new_entry = {
                "student_id": fac_id,
                "name": name,
                "checkin": now_iso,
                "checkout": None
            }
            attendance.append(new_entry)
            msg = f"Check-in successful for {name}"
        else:
            # Check-out: Find the last entry for this user that doesn't have a checkout
            found = False
            for i in range(len(attendance) - 1, -1, -1):
                if attendance[i]["student_id"] == fac_id and attendance[i]["checkout"] is None:
                    attendance[i]["checkout"] = now_iso
                    found = True
                    break
            
            if not found:
                # Fallback: if no active check-in found, just create a new one with checkout? 
                # Better to return error or handle gracefully
                return JSONResponse({"success": False, "error": "No active check-in found for check-out"})
            msg = f"Check-out successful for {name}"
            
        with open(att_file, "w") as f:
            json.dump(attendance, f, indent=2)
            
        return JSONResponse({"success": True, "message": msg})
        
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
