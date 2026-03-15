import cv2
import pickle
import os
import numpy as np
from flask import Flask, render_template, request, redirect, url_for, Response
from sklearn.neighbors import KNeighborsClassifier
from datetime import datetime, timedelta
import csv
import time
from win32com.client import Dispatch


app = Flask(__name__)

camera = cv2.VideoCapture(0)
facedetect = cv2.CascadeClassifier('data/haarcascade_frontalface_default.xml')

with open('data/names.pkl', 'rb') as w:
    LABELS = pickle.load(w)
with open('data/faces_data.pkl', 'rb') as f:
    FACES = pickle.load(f)

knn = KNeighborsClassifier(n_neighbors=5)
knn.fit(FACES, LABELS)

COL_NAMES = ['NAME', 'TIME']

# Initialize or load last_attendance_time
if os.path.exists('data/last_attendance_time.pkl'):
    with open('data/last_attendance_time.pkl', 'rb') as f:
        last_attendance_time = pickle.load(f)
else:
    last_attendance_time = {}

def add_f(name):
    video = cv2.VideoCapture(0)
    facedetect = cv2.CascadeClassifier("data/haarcascade_frontalface_default.xml")
    faces_data = []
    i = 0

    while True:
        ret, frame = video.read()

        if not ret:
            print("Error: Could not read frame")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = facedetect.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            crop_img = gray[y:y + h, x:x + w]  # Convert to grayscale
            resized_img = cv2.resize(crop_img, (50, 50)).flatten()

            # Ensure proper reshaping
            if resized_img.shape[0] == 2500:  # 50x50 image size
                faces_data.append(resized_img)
            else:
                print("Error: Incorrect dimensions for resized_img.")

            i += 1
            cv2.putText(frame, str(len(faces_data)), (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        cv2.imshow("frame", frame)
        k = cv2.waitKey(1)
        if k == ord('q') or len(faces_data) == 100:
            break

    video.release()
    cv2.destroyAllWindows()

    if len(faces_data) == 100:
        faces_data = np.asarray(faces_data)
        faces_data = faces_data.reshape(faces_data.shape[0], -1)

        if os.path.exists('data/faces_data.pkl'):
            with open('data/faces_data.pkl', 'rb') as f:
                faces = pickle.load(f)
            with open('data/names.pkl', 'rb') as f:
                names = pickle.load(f)
        else:
            faces = np.empty((0, 2500), dtype=int)
            names = []

        if faces_data.shape[1] == 2500:
            faces = np.append(faces, faces_data, axis=0)
            names += [name] * faces_data.shape[0]

            with open('data/faces_data.pkl', 'wb') as f:
                pickle.dump(faces, f)
            with open('data/names.pkl', 'wb') as f:
                pickle.dump(names, f)
        else:
            print("Error: Incorrect dimensions for faces_data.")

def test():
    video = cv2.VideoCapture(0)
    facedetect = cv2.CascadeClassifier('data/haarcascade_frontalface_default.xml')

    with open('data/names.pkl', 'rb') as w:
        LABELS = pickle.load(w)
    with open('data/faces_data.pkl', 'rb') as f:
        FACES = pickle.load(f)

    knn = KNeighborsClassifier(n_neighbors=5)
    knn.fit(FACES, LABELS)

    speaker = Dispatch("SAPI.SpVoice")

    while True:
        ret, frame = video.read()

        if not ret:
            print("Error: Could not read frame")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = facedetect.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            crop_img = gray[y:y + h, x:x + w]
            resized_img = cv2.resize(crop_img, (50, 50)).flatten().reshape(1, -1)
            output = knn.predict(resized_img)

            ts = time.time()
            date = datetime.fromtimestamp(ts).strftime("%d-%m-%Y")
            timestamp = datetime.fromtimestamp(ts).strftime("%H:%M:%S")
            exist = os.path.isfile(f"Attendance/Attendance_{date}.csv")

            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 1)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (50, 50, 255), 2)
            cv2.rectangle(frame, (x, y - 40), (x + w, y), (50, 50, 255), -1)
            cv2.putText(frame, str(output[0]), (x, y - 15), cv2.FONT_HERSHEY_COMPLEX, 1, (255, 255, 255), 1)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (50, 50, 255), 1)
            attendance = [str(output[0]), str(timestamp)]

            # Check if 3 hours have passed since last attendance
            if output[0] in last_attendance_time:
                last_time = last_attendance_time[output[0]]
                if (datetime.now() - last_time) > timedelta(hours=3):
                    last_attendance_time[output[0]] = datetime.now()
                    with open(f"Attendance/Attendance_{date}.csv", "a", newline="") as csvfile:
                        writer = csv.writer(csvfile)
                        if exist:
                            writer.writerow(attendance)
                        else:
                            writer.writerow(COL_NAMES)
                            writer.writerow(attendance)

                    speaker.Speak(f"Welcome {output[0]}!")

            else:
                last_attendance_time[output[0]] = datetime.now()
                with open(f"Attendance/Attendance_{date}.csv", "a", newline="") as csvfile:
                    writer = csv.writer(csvfile)
                    if exist:
                        writer.writerow(attendance)
                    else:
                        writer.writerow(COL_NAMES)
                        writer.writerow(attendance)

                speaker.Speak(f"Welcome {output[0]}!")

        cv2.imshow("Frame", frame)
        k = cv2.waitKey(1)

        if k == ord('q'):
            break

    # Save last attendance times
    with open('data/last_attendance_time.pkl', 'wb') as f:
        pickle.dump(last_attendance_time, f)

    video.release()
    cv2.destroyAllWindows()

def gen_frames():
    while True:
        success, frame = camera.read()
        if not success:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = facedetect.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            crop_img = gray[y:y + h, x:x + w]
            resized_img = cv2.resize(crop_img, (50, 50)).flatten().reshape(1, -1)
            output = knn.predict(resized_img)

            ts = datetime.now().strftime("%H:%M:%S")
            attendance = f"Welcome, {output[0]}!"
            cv2.putText(frame, attendance, (x, y - 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            date = datetime.now().strftime("%d-%m-%Y")
            attendance_file_path = f"Attendance/Attendance_{date}.csv"
            exist = os.path.isfile(attendance_file_path)

            with open(attendance_file_path, "a", newline="") as csvfile:
                writer = csv.writer(csvfile)
                if exist:
                    writer.writerow([output[0], ts])
                else:
                    writer.writerow(COL_NAMES)
                    writer.writerow([output[0], ts])

            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_face', methods=['GET', 'POST'])
def add_face():
    if request.method == 'POST':
        name = request.form['name']
        add_f(name)
        return redirect(url_for('index'))
    return render_template('add_face.html')

@app.route('/mark_attendance')
def mark_attendance():
    return render_template('mark_attendance.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/view_attendance')
def view_attendance():
    attendance_files = os.listdir("Attendance")
    attendance_files.sort(reverse=True)
    attendance_data = []

    for file in attendance_files:
        with open(os.path.join("Attendance", file), 'r') as csvfile:
            reader = csv.reader(csvfile)
            data = list(reader)
            attendance_data.append({
                'date': file.split('_')[1].split('.')[0],
                'data': data[1:]
            })

    return render_template('view_attendance.html', attendance_data=attendance_data)

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    app.run(debug=True) 