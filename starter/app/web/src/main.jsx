import { createRoot } from "react-dom/client";
import { useState } from "react";

const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

function App() {
  const [message, setMessage] = useState("");
  async function book(event) {
    event.preventDefault();
    const res = await fetch(`${API}/bookings`, { method: "POST", body: new FormData(event.target) });
    const body = await res.json();
    setMessage(res.ok ? `Held. Pay before ${body.pay_before}` : body.detail);
  }
  return (
    <main>
      <h1>Book a pitch</h1>
      <form onSubmit={book}>
        <input name="pitch" placeholder="Pitch" required />
        <input name="day" type="date" required />
        <input name="hour" type="number" min="6" max="22" required />
        <input name="name" placeholder="Name" required />
        <input name="phone" placeholder="Phone" required />
        <button>Hold for 10 minutes</button>
      </form>
      <p>{message}</p>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
