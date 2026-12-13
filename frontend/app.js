const list = document.getElementById("list");
const form = document.getElementById("form");
const input = document.getElementById("text");

async function loadNotes() {
  const res = await fetch("/api/notes");
  const notes = await res.json();
  list.replaceChildren(...notes.map(n => {
    const li = document.createElement("li");
    li.textContent = n.text;
    return li;
  }));
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  await fetch("/api/notes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: input.value })
  });
  input.value = "";
  loadNotes();
});

fetch("/version").then(r => r.json())
  .then(v => document.getElementById("version").textContent = "API v" + v.version)
  .catch(() => {});

loadNotes();
