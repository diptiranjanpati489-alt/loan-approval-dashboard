# loan-approval-dashboard
A machine learning-powered Flask web application that predicts loan approval based on applicant financial data, with an interactive admin dashboard for application analytics, prediction confidence, and user management.
## ⚙️ Installation and Setup

Follow the steps below to set up and run the Loan Approval Prediction System on your local machine.

### 1. Clone the Repository

```bash
git clone https://github.com/diptiranjanpati489-alt/loan-approval-dashboard.git
```

Navigate to the project folder:

```bash
cd loan-approval-dashboard
```

---

### 2. Create a Virtual Environment

Create a Python virtual environment using:

```bash
python -m venv .venv
```

---

### 3. Activate the Virtual Environment

#### Windows PowerShell

```powershell
.venv\Scripts\Activate.ps1
```

#### Windows Command Prompt

```cmd
.venv\Scripts\activate
```

After successful activation, you should see:

```text
(.venv)
```

at the beginning of your terminal.

---

### 4. Upgrade pip

Upgrade pip to the latest available version:

```bash
python -m pip install --upgrade pip
```

---

### 5. Install Required Dependencies

Install all required Python packages using the `requirements.txt` file:

```bash
pip install flask pandas numpy scikit-learn joblib gunicorn
```

---

### 6. Run the Application

Start the Flask application:

```bash
python app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000
```

---

### 7. Stop the Application

To stop the Flask server, press:

```text
Ctrl + C
```
