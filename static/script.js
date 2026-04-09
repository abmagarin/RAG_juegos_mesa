async function uploadFile() {
  const fileInput = document.getElementById("pdfFile");
  const status = document.getElementById("uploadStatus");
  if (!fileInput.files[0]) return alert("Selecciona un archivo");

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);

  status.innerText = "Subiendo e indexando... espera...";
  const response = await fetch("/upload", { method: "POST", body: formData });
  const data = await response.json();
  status.innerText = data.message || data.detail;
}

async function askQuestion() {
  const query = document.getElementById("userQuery").value;
  const chatBox = document.getElementById("chatBox");
  if (!query) return;

  chatBox.innerHTML += `<div class="msg user">${query}</div>`;
  document.getElementById("userQuery").value = ""; // Limpiar el input

  const loadingId = "loading-" + Date.now();
  chatBox.innerHTML += `<div id="${loadingId}" class="msg bot">Analizando el documento y pensando la respuesta...</div>`;
  chatBox.scrollTop = chatBox.scrollHeight;

  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: query }),
    });

    const data = await response.json();

    // Eliminar el mensaje de "escribiendo..."
    document.getElementById(loadingId).remove();

    // Mostrar la respuesta real de la IA
    chatBox.innerHTML += `<div class="msg bot"><b>Respuesta:</b><br>${data.answer}</div>`;

    let sourceHtml = data.sources
      .map((s) => `<li><small>${s.substring(0, 150)}...</small></li>`)
      .join("");
    chatBox.innerHTML += `<div class="msg bot" style="background: #f0f0f0; font-size: 0.8em;"><b>Fuentes usadas:</b><ul>${sourceHtml}</ul></div>`;
  } catch (error) {
    document.getElementById(loadingId).innerText =
      "Error al conectar con el servidor.";
  }

  chatBox.scrollTop = chatBox.scrollHeight;
}
