# Application Security - Lab 5: Meme Service

A meme service with user authentication, built for the Application Security laboratory (Poznan University of Technology).

Users can register, activate their account, log in, reset their password, upload memes, search them by keyword, comment them and rate them. Admins can delete any content and ban users.

The **back-end** uses **Python**, **FastAPI** and **MySQL** (MariaDB with XAMPP).
The **front-end** uses **React** and **CSS**. It runs in the browser.

## 1. Project structure

```
Application_Security/
├── index.html              ← front-end page
├── css/
│   └── style.css           ← front-end style
├── js/
│   └── main.jsx            ← front-end code (React)
├── python/
│   ├── main.py             ← creates the app, CORS, connects the routes
│   ├── config.py           ← all the constants (durations, limits, upload folder)
│   ├── db.py               ← database connection
│   ├── security.py         ← bcrypt, tokens, SHA-256 hashes
│   ├── schemas.py          ← Pydantic models (what the API accepts)
│   ├── dependencies.py     ← session check, admin check
│   ├── requirements.txt
│   ├── api/                ← the routes (endpoints)
│   │   ├── auth.py         ← register, activate, login, logout, me, password reset
│   │   ├── memes.py        ← list, search, upload and delete memes
│   │   ├── comments.py     ← add and delete comments
│   │   ├── ratings.py      ← rate a meme, remove your rating
│   │   └── admin.py        ← list users, ban and unban
│   ├── services/
│   │   └── memes.py        ← checks and saves the uploaded image files
│   └── uploads/            ← created automatically, stores the meme images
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

## 4. Create the database and the tables

Open phpMyAdmin ([http://localhost/phpmyadmin](http://localhost/phpmyadmin)), copy and run the content below in the SQL tab:

```sql
DROP DATABASE IF EXISTS app_security;

CREATE DATABASE app_security
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE app_security;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash CHAR(60) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    is_banned BOOLEAN NOT NULL DEFAULT FALSE,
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

CREATE TABLE IF NOT EXISTS memes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    image_filename VARCHAR(255) NOT NULL UNIQUE,
    mime_type VARCHAR(50) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_memes_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meme_id INT NOT NULL,
    user_id INT NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_comments_meme
        FOREIGN KEY (meme_id) REFERENCES memes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_comments_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ratings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meme_id INT NOT NULL,
    user_id INT NOT NULL,
    score TINYINT NOT NULL CHECK (score BETWEEN 1 AND 5),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_meme_rating (user_id, meme_id),
    CONSTRAINT fk_ratings_meme
        FOREIGN KEY (meme_id) REFERENCES memes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_ratings_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
);
```

**Warning:** the script starts with `DROP DATABASE`, so it deletes all existing data. Only run it again if you want to start from scratch.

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

### In the browser

- **Registration:** the message "Account created. Check the server console for the activation link." appears. The activation link is printed in the **back-end terminal** (uvicorn).
- **Activation:** open the link from the console. The message "Account activated" appears.
- **Login and logout:** log in, then log out.
- **Password reset:** the reset link is printed in the **back-end terminal**. It points to the front-end page with `?token=...`.

### In the API documentation

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Use this address and not `localhost`, so that the session cookie is sent to the same host as the API. You do not need to click **Authorize**: the session cookie is set by `POST /api/login`.

Suggested order:

1. `POST /api/register`, then activate the account with the link from the terminal.
2. `POST /api/login`: `200` and a `session_id` cookie.
3. `POST /api/memes`: upload a JPEG, PNG or WEBP image with a title, `201`.
4. `GET /api/memes`: the list, with `avg_rating`, `my_rating` and `comments`.
5. `POST /api/memes/{meme_id}/comments` and `POST /api/memes/{meme_id}/rate`.
6. `DELETE /api/memes/{meme_id}/rate` removes your rating.

To test admin routes, make your account an admin first in phpMyAdmin:

```sql
UPDATE users SET role = 'admin' WHERE email = 'your.email@student.put.poznan.pl';
```

Then log in again, and try `GET /api/admin/users` and `PATCH /api/admin/users/{user_id}/ban`.

## 9. API endpoints

| Method | Route | Who | Success | Other responses |
|---|---|---|---|---|
| POST | `/api/register` | everyone | `201` | `409` email in use, `422` invalid data |
| GET | `/api/activate?token=...` | everyone | `200` | `400` invalid link, `410` expired |
| POST | `/api/login` | everyone | `200` + cookie | `401` wrong email, password or inactive or banned account |
| POST | `/api/logout` | everyone | `200` | |
| GET | `/api/me` | logged in | `200` | `401` not logged in |
| POST | `/api/password-reset/request` | everyone | `200` always | |
| GET | `/api/password-reset/verify?token=...` | everyone | `200` | `400` invalid or used, `410` expired |
| POST | `/api/password-reset/confirm` | everyone | `200` | `400` invalid or used, `410` expired, `422` weak password |
| GET | `/api/memes?q=...` | everyone | `200` | `422` query too long |
| POST | `/api/memes` | logged in | `201` | `400` file too large or empty, `415` not a JPEG, PNG or WEBP |
| DELETE | `/api/memes/{meme_id}` | owner or admin | `200` | `403` not allowed, `404` not found |
| POST | `/api/memes/{meme_id}/comments` | logged in | `201` | `404` meme not found, `422` empty comment |
| DELETE | `/api/comments/{comment_id}` | author or admin | `200` | `403` not allowed, `404` not found |
| POST | `/api/memes/{meme_id}/rate` | logged in | `200` | `404` meme not found, `422` score not between 1 and 5 |
| DELETE | `/api/memes/{meme_id}/rate` | logged in | `200` | `404` no rating to remove |
| GET | `/api/admin/users` | admin | `200` | `403` not an admin |
| PATCH | `/api/admin/users/{user_id}/ban` | admin | `200` | `400` you cannot ban yourself, `403`, `404` |

Images are served from `http://127.0.0.1:8000/uploads/<file name>`.

## 10. Common problems

- **"Could not reach the server."** The back-end is not running, or the front-end is not at `http://localhost:5500`. Check the back-end terminal.
- **`No module named 'api'`.** The terminal is not in the `python/` folder, or the `api/` folder is missing its `__init__.py`.
- **`ImportError` on `config`, `schemas` or `dependencies`.** One of the files is missing or is an older version. Replace the whole `python/` folder with the new one.
- **`Form data requires "python-multipart"`.** Run `pip install -r requirements.txt` again in the venv.
- **Login works but `/api/me` returns 401.** Use `http://localhost:5500` for the front-end and `http://127.0.0.1:8000/docs` for the API tests. Cookies are tied to the host name.
- **No cookie in the browser.** Make sure `allow_credentials=True` is set in `main.py`, and that the front-end runs on `http://localhost:5500`.
- **Upload fails in the browser.** Check that the request uses `FormData` with the fields `title` and `file`, and `credentials: "include"`.
- **Delete fails in the browser with a CORS error.** `DELETE` and `PATCH` must be in `allow_methods` in `main.py`.
- **Image does not show.** The front-end must put `http://localhost:8000` in front of `image_url`, for example `http://localhost:8000/uploads/abc.jpg`.
- **Activation link says "Invalid activation link".** The link was already used, or it was copied wrong. Each link works only once.
- **Reset link says "Invalid reset link".** The link was already used, or it has expired (15 minutes).
- **`python` not found.** Replace `python` with `py` in the commands.

## 11. Notes

- The database settings are in `python/db.py`: user `root`, no password, database `app_security`. This is fine for the lab only.
- `COOKIE_SECURE` is set to `False` in `python/config.py` because the lab runs on HTTP. Set it to `True` in production, with HTTPS.
- Activation and reset links are printed in the console, not sent by email.
- The uploaded images are stored in `python/uploads/`. Images are checked by their first bytes, not by their file name. A file renamed to `.jpg` is refused if it is not really an image.
- Add `venv/`, `__pycache__/` and `python/uploads/` to your `.gitignore` file, so they are not sent to GitHub.