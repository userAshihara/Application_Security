# User Authentication - Lab 4

This project is a user authentication module: registration, activation, login, session management and password reset.

The **back-end** uses **Python**, **FastAPI** and **MySQL** (MariaDB with XAMPP).
The **front-end** uses **React** and **CSS**. It runs in the browser.

## 1. Project structure

```
Application_Security/
├── index.html        ← front-end page
├── css/
│   └── style.css     ← front-end style
├── js/
│   └── main.jsx      ← front-end code (React)
├── python/
│   ├── main.py       ← API routes (register, activate, login, logout, me, password reset)
│   ├── security.py   ← password hashing (bcrypt) and tokens and SHA-256 hashes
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

CREATE TABLE IF NOT EXISTS sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    session_token_hash CHAR(64) NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS password_resets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    reset_token_hash CHAR(64) NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    already_use BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_password_resets_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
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

**Do not double-click `index.html`.** The page must be opened through the local server, otherwise `main.jsx` will not work.

## 8. Test the project

Open the front-end at [http://localhost:5500](http://localhost:5500).

- **Registration:** the message "Account created. Check the server console for the activation link." appears. The activation link is printed in the **back-end terminal** (uvicorn).
- **Activation:** open the link from the console. The response is `{"message": "Account activated. You can now log in."}`.
- **Login, logout and session:** log in, then check `GET /api/me`.
- **Password reset:** the reset link is printed in the **back-end terminal**. It points to the front-end page with `?token=...`.

To test the API directly, open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Use this address and not `localhost`, so that the session cookie is sent to the same host as the API.

- **POST /api/register**: `201` if it works, `409` if the email is already used, `422` if the data is not valid.
- **GET /api/activate?token=...**: `200` if it works, `400` if the token is invalid or already used, `410` if it has expired.
- **POST /api/login**: `200` and a `session_id` cookie, `401` for a wrong email, a wrong password or an inactive account.
- **GET /api/me**: `200` with the user data when logged in, `401` otherwise.
- **POST /api/logout**: `200`, the session is deleted.
- **POST /api/password-reset/request**: always `200`, whether or not the email exists.
- **GET /api/password-reset/verify?token=...**: `200` if the link is valid, `400` if invalid or used, `410` if expired.
- **POST /api/password-reset/confirm**: `200` if the password is changed, `400` for an invalid or used link, `410` if expired, `422` if the new password is weak.

## 9. Common problems

- **"Could not reach the server."** The back-end is not running, or the front-end is not at `http://localhost:5500`. Check the back-end terminal.
- **Login works but `/api/me` returns 401.** Check that the front-end calls the API with `credentials: "include"`, and that the API is reached at `http://localhost:8000` (not `127.0.0.1`) when used from the front-end. Cookies are tied to the host name.
- **No cookie in the browser.** Make sure `allow_credentials=True` is set in `main.py`, and that the front-end runs on `http://localhost:5500`.
- **Blank page or no form.** Check your internet connection. Press F12 in the browser to see the error messages.
- **`python` not found.** Replace `python` with `py` in the commands.
- **Activation link says "Invalid activation link".** The link was already used, or it was copied wrong. Each link works only once.
- **Reset link says "Invalid reset link".** The link was already used, or a newer reset was requested (not an issue in this version, but check the console for the latest link).

## 10. Notes

- The database settings are in `python/db.py`: user `root`, no password, database `app_security`. This is fine for the lab only.
- `COOKIE_SECURE` is set to `False` in `main.py` because the lab runs on HTTP. Set it to `True` in production, with HTTPS.
- Activation and reset links are printed in the console, not sent by email.
- Do not commit the `venv/` folder to GitHub. Add `venv/` and `__pycache__/` to your `.gitignore` file.