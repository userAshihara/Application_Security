const { useState } = React;

const API_URL = "http://127.0.0.1:8000/api/register";

function RegisterForm() {
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");
    setError("");
    setSending(true);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const data = await response.json();

      if (!response.ok) {
        setError(readError(data));
        return;
      }

      setMessage(data.message || "Account created.");
      setForm({ first_name: "", last_name: "", email: "", password: "" });
    } catch (err) {
      setError("Could not reach the server.");
    } finally {
      setSending(false);
    }
  }

  return (
    <form className="register-box" onSubmit={handleSubmit}>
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

      <label>
        Password
        <input
          type="password"
          name="password"
          value={form.password}
          onChange={handleChange}
          required
          minLength={8}
        />
      </label>
      <PasswordMeter password={form.password} />

      <button type="submit" disabled={sending}>
        {sending ? "Sending..." : "Create account"}
      </button>

      {message ? <p className="message">{message}</p> : null}
      {error ? <p className="message error">{error}</p> : null}
    </form>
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
  return "Registration failed.";
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<RegisterForm />);
