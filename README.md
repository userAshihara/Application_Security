# User Registration - Lab 3

This project is a user registration module.
The **back-end** uses **Python**, **FastAPI** and **MySQL** (MariaDB with XAMPP).
The **front-end** uses **React** and **CSS**. It runs in the browser.

## 1. Project structure

```
Application_Security/
├── index.html        ← front-end page
├── css/
│   └── style.css     ← front-end style
├── js/
│   └── main.js       ← front-end code (React)
├── python/
│   ├── main.py       ← API routes (register and activate)
│   ├── security.py   ← password hashing (bcrypt) and tokens (SHA-256)
│   ├── db.py         ← database connection
│   └── requirements.txt
└── README.md
```

## 2. What you need

- XAMPP (with MySQL and Apache)
- Python 3.10 or newer
- A web browser (Chrome, Edge or Firefox)
- An internet connection (React is loaded from the internet)

## 3. Start the database

1. Open the **XAMPP Control Panel**.
2. Click **Start** next to **MySQL**. It must turn green.
3. Click **Start** next to **Apache**. It must turn green.

## 4. Create the database and the table

Open phpMyAdmin ([http://localhost/phpmyadmin](http://localhost/phpmyadmin)), copy and run the content below in the **SQL** tab:

```sql
CREATE DATABASE IF NOT EXISTS app_security
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE app_security;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash CHAR(60) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    activation_token_hash CHAR(64) NULL UNIQUE,
    token_expires_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login DATETIME NULL
);
```

## 5. Install the Python project

Open a terminal in the `python/` folder.

**Windows (PowerShell):**

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

If PowerShell blocks the activation, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 6. Start the back-end

Keep the terminal in the `python/` folder, with the virtual environment active (you should see `(venv)`), and run:

```powershell
uvicorn main:app --reload
```

The server runs on [http://127.0.0.1:8000](http://127.0.0.1:8000).
**Keep this terminal open.**

## 7. Start the front-end

Open a **second** terminal in the **main project folder** (the one that contains `index.html`). If you are still in `python/`, go back up first:

```powershell
cd ..
python -m http.server 5500
```

**Keep this terminal open.**

Then open [http://localhost:5500](http://localhost:5500) in your browser.

**Do not double-click `index.html`.** The page must be opened through the local server, otherwise `main.js` will not work.

## 8. Test the project

Open the registration form at [http://localhost:5500](http://localhost:5500) and fill it in.

- **Valid data:** the message "Account created. Check the server console for the activation link." appears. The activation link is printed in the **back-end terminal** (uvicorn).
- **Same email again:** the message "Email already in use" appears.
- **Weak password:** the server refuses it. The password strength meter also shows Weak, Medium or Strong while you type.

The activation link is not sent by email. It is printed in the console after each registration.

To test the API directly, open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). You can test every endpoint from this page:

- **POST /api/register**: creates an account. Returns `201` if it works, `409` if the email already exists, `422` if the data is not valid.
- **GET /api/activate?token=...**: activates an account. Returns `200` if it works, `400` if the token is invalid or already used, `410` if the token has expired.

## 9. Common problems

- **"Could not reach the server."** The back-end is not running, or the front-end is not at `http://localhost:5500`. Check the back-end terminal.
- **Blank page or no form.** Check your internet connection. Press F12 in the browser to see the error messages.
- **`python` not found.** Replace `python` with `py` in the commands.
- **Activation link says "Invalid activation link".** The link was already used, or it was copied wrong. Each link works only once.

## 10. Notes

- The database settings are in `python/db.py`: user `root`, no password, database `app_security`. This is fine for the lab only.
- Do not commit the `venv/` folder to GitHub. Add `venv/` and `__pycache__/` to your `.gitignore` file.