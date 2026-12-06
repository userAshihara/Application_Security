const { useState, useEffect } = React;

const API_BASE = "http://localhost:8000";

function App() {
  const [view, setView] = useState("register");
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function loadUser() {
      try {
        const response = await fetch(API_BASE + "/api/me", {
          credentials: "include",
        });
        if (response.ok) {
          const data = await response.json();
          if (!cancelled) {
            setUser(data);
          }
        }
      } catch (err) {
        // The API may be offline. The forms still render.
      } finally {
        if (!cancelled) {
          setChecking(false);
        }
      }
    }

    loadUser();
    return () => {
      cancelled = true;
    };
  }, []);

  if (checking) {
    return (
      <div className="auth-box">
        <p className="message">Loading...</p>
      </div>
    );
  }

  if (user) {
    return <AccountPanel user={user} onLogout={() => setUser(null)} />;
  }

  if (view === "login") {
    return (
      <LoginForm
        onLoggedIn={setUser}
        onSwitch={() => setView("register")}
      />
    );
  }

  return <RegisterForm onSwitch={() => setView("login")} />;
}

function RegisterForm({ onSwitch }) {
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  const passwordsDiffer =
    form.confirm_password !== "" && form.password !== form.confirm_password;

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");
    setError("");

    if (form.password !== form.confirm_password) {
      setError("Passwords do not match.");
      return;
    }

    setSending(true);

    try {
      const response = await fetch(API_BASE + "/api/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          first_name: form.first_name,
          last_name: form.last_name,
          email: form.email,
          password: form.password,
        }),
      });
      const data = await response.json();

      if (!response.ok) {
        setError(readError(data));
        return;
      }

      setMessage(data.message || "Account created.");
      setForm({
        first_name: "",
        last_name: "",
        email: "",
        password: "",
        confirm_password: "",
      });
    } catch (err) {
      setError("Could not reach the server.");
    } finally {
      setSending(false);
    }
  }

  return (
    <form className="auth-box" onSubmit={handleSubmit}>
      <h1>Register</h1>

      <label>
        First name
        <input
          name="first_name"
          value={form.first_name}
          onChange={handleChange}
          required
          maxLength={50}
        />
      </label>

      <label>
        Last name
        <input
          name="last_name"
          value={form.last_name}
          onChange={handleChange}
          required
          maxLength={50}
        />
      </label>

      <label>
        Email
        <input
          type="email"
          name="email"
          value={form.email}
          onChange={handleChange}
          required
        />
      </label>

      <PasswordField
        label="Password"
        name="password"
        value={form.password}
        onChange={handleChange}
        minLength={8}
      />
      <PasswordMeter password={form.password} />

      <PasswordField
        label="Confirm password"
        name="confirm_password"
        value={form.confirm_password}
        onChange={handleChange}
        minLength={8}
      />
      {passwordsDiffer ? <p className="field-error">Passwords do not match.</p> : null}

      <button type="submit" disabled={sending || passwordsDiffer}>
        {sending ? "Sending..." : "Create account"}
      </button>

      {message ? <p className="message">{message}</p> : null}
      {error ? <p className="message error">{error}</p> : null}

      <p className="switch">
        Already have an account?{" "}
        <button type="button" className="link" onClick={onSwitch}>
          Log in
        </button>
      </p>
    </form>
  );
}

function LoginForm({ onLoggedIn, onSwitch }) {
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSending(true);

    try {
      const response = await fetch(API_BASE + "/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(form),
      });
      const data = await response.json();

      if (!response.ok) {
        setError(readError(data));
        return;
      }

      const me = await fetch(API_BASE + "/api/me", { credentials: "include" });
      if (!me.ok) {
        setError("Logged in, but the session could not be read.");
        return;
      }
      onLoggedIn(await me.json());
    } catch (err) {
      setError("Could not reach the server.");
    } finally {
      setSending(false);
    }
  }

  return (
    <form className="auth-box" onSubmit={handleSubmit}>
      <h1>Log in</h1>

      <label>
        Email
        <input
          type="email"
          name="email"
          value={form.email}
          onChange={handleChange}
          required
        />
      </label>

      <PasswordField
        label="Password"
        name="password"
        value={form.password}
        onChange={handleChange}
      />

      <button type="submit" disabled={sending}>
        {sending ? "Logging in..." : "Log in"}
      </button>

      {error ? <p className="message error">{error}</p> : null}

      <p className="switch">
        Need an account?{" "}
        <button type="button" className="link" onClick={onSwitch}>
          Register
        </button>
      </p>
    </form>
  );
}

function AccountPanel({ user, onLogout }) {
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function handleLogout() {
    setError("");
    setSending(true);

    try {
      const response = await fetch(API_BASE + "/api/logout", {
        method: "POST",
        credentials: "include",
      });
      const data = await response.json();

      if (!response.ok) {
        setError(readError(data));
        return;
      }

      onLogout();
    } catch (err) {
      setError("Could not reach the server.");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="auth-box">
      <h1>Account</h1>
      <p className="account-name">
        {user.first_name} {user.last_name}
      </p>
      <p className="account-email">{user.email}</p>
      <button type="button" onClick={handleLogout} disabled={sending}>
        {sending ? "Logging out..." : "Log out"}
      </button>
      {error ? <p className="message error">{error}</p> : null}
    </div>
  );
}

function PasswordField({ label, name, value, onChange, minLength }) {
  const [visible, setVisible] = useState(false);

  return (
    <label>
      {label}
      <span className="password-field">
        <input
          type={visible ? "text" : "password"}
          name={name}
          value={value}
          onChange={onChange}
          required
          minLength={minLength}
        />
        <button
          type="button"
          className="toggle"
          onClick={() => setVisible((current) => !current)}
        >
          {visible ? "Hide" : "Show"}
        </button>
      </span>
    </label>
  );
}

function getPasswordScore(password) {
  let score = 0;
  if (password.length >= 8) score++;
  if (/[a-z]/.test(password)) score++;
  if (/[A-Z]/.test(password)) score++;
  if (/[0-9]/.test(password)) score++;
  if (/[^A-Za-z0-9]/.test(password)) score++;
  return score;
}

function PasswordMeter({ password }) {
  if (!password) return null;

  const score = getPasswordScore(password);
  let label = "Weak";
  let color = "#c00";
  if (score >= 5) {
    label = "Strong";
    color = "#2a7a2a";
  } else if (score >= 3) {
    label = "Medium";
    color = "#e69500";
  }

  return (
    <div className="meter">
      <div className="meter-bar">
        <div
          className="meter-fill"
          style={{ width: (score / 5) * 100 + "%", background: color }}
        />
      </div>
      <p className="meter-label" style={{ color: color }}>{label}</p>
    </div>
  );
}

function readError(data) {
  const detail = data && data.detail;
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(" ");
  }
  return "Request failed.";
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
