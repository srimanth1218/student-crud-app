/**
 * script.js  –  Student CRUD Application
 * ----------------------------------------
 * All frontend logic: API calls, DOM manipulation, form validation,
 * search, notifications, and modal management.
 *
 * Uses the native fetch() API — no external libraries required.
 * API base URL is configured in config.js.
 */

"use strict";

// ============================================================
// Helpers – API
// ============================================================

/**
 * Build a full URL from a path.
 * When CONFIG.API_BASE_URL is empty, uses the current origin (same-server).
 */
function apiUrl(path) {
  return `${CONFIG.API_BASE_URL}${path}`;
}

/**
 * Generic fetch wrapper.
 * Returns parsed JSON on success; throws an Error with the server message on failure.
 */
async function apiFetch(path, options = {}) {
  const url = apiUrl(path);
  const defaults = {
    headers: { "Content-Type": "application/json" },
  };
  const response = await fetch(url, { ...defaults, ...options });

  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const json = await response.json();
      detail = json.detail || JSON.stringify(json);
    } catch (_) { /* ignore parse errors */ }
    throw new Error(detail);
  }

  // 204 No Content
  if (response.status === 204) return null;
  return response.json();
}

// ============================================================
// API functions
// ============================================================

async function fetchStudents(search = "") {
  const params = search ? `?search=${encodeURIComponent(search)}` : "";
  return apiFetch(`${CONFIG.ENDPOINTS.students}${params}`);
}

async function fetchStudent(id) {
  return apiFetch(CONFIG.ENDPOINTS.student(id));
}

async function createStudent(data) {
  return apiFetch(CONFIG.ENDPOINTS.students, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

async function updateStudent(id, data) {
  return apiFetch(CONFIG.ENDPOINTS.student(id), {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

async function deleteStudent(id) {
  return apiFetch(CONFIG.ENDPOINTS.student(id), { method: "DELETE" });
}

// ============================================================
// Toast notifications
// ============================================================

function showToast(message, type = "success") {
  const icons = { success: "✅", error: "❌", warning: "⚠️" };
  const container = document.getElementById("toastContainer");

  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${icons[type] || "ℹ️"}</span>
    <span class="toast-text">${escapeHtml(message)}</span>
  `;
  container.appendChild(toast);

  // Auto-remove after 3.5 s
  setTimeout(() => {
    toast.classList.add("hiding");
    setTimeout(() => toast.remove(), 350);
  }, 3500);
}

// ============================================================
// Utility helpers
// ============================================================

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function formatDate(isoString) {
  if (!isoString) return "–";
  const d = new Date(isoString);
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "2-digit" });
}

function showLoading(tbodyEl) {
  tbodyEl.innerHTML = `
    <tr><td colspan="7">
      <div class="loading-overlay">
        <div class="spinner"></div>
        Loading students…
      </div>
    </td></tr>`;
}

function showEmpty(tbodyEl, searchTerm) {
  const msg = searchTerm
    ? `No students found matching "<strong>${escapeHtml(searchTerm)}</strong>".`
    : "No students yet. Click <strong>Add Student</strong> to get started.";
  tbodyEl.innerHTML = `
    <tr><td colspan="7">
      <div class="empty-state">
        <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
          <circle cx="9" cy="7" r="4"/>
          <path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
        </svg>
        <h3>No Students Found</h3>
        <p>${msg}</p>
      </div>
    </td></tr>`;
}

// ============================================================
// Render table rows
// ============================================================

function renderStudents(students, searchTerm = "") {
  const tbody = document.getElementById("studentsTableBody");

  // Update stat counts
  document.getElementById("searchCount").textContent = students.length;

  if (!students.length) {
    showEmpty(tbody, searchTerm);
    return;
  }

  tbody.innerHTML = students
    .map(
      (s) => `
    <tr data-id="${s.id}">
      <td><span style="color:var(--text-muted);font-size:.8rem">#${s.id}</span></td>
      <td><strong>${escapeHtml(s.name)}</strong></td>
      <td><a href="mailto:${escapeHtml(s.email)}" style="color:var(--primary);text-decoration:none">${escapeHtml(s.email)}</a></td>
      <td>${s.age}</td>
      <td><span class="badge">${escapeHtml(s.course)}</span></td>
      <td style="color:var(--text-muted);font-size:.82rem">${formatDate(s.created_at)}</td>
      <td>
        <div class="actions-cell">
          <button class="btn btn-secondary btn-sm view-btn" data-id="${s.id}" title="View details">👁 View</button>
          <button class="btn btn-primary btn-sm edit-btn" data-id="${s.id}" title="Edit student">✏️ Edit</button>
          <button class="btn btn-danger btn-sm delete-btn" data-id="${s.id}" data-name="${escapeHtml(s.name)}" title="Delete student">🗑 Delete</button>
        </div>
      </td>
    </tr>`
    )
    .join("");
}

// ============================================================
// Load & display students
// ============================================================

async function loadStudents(searchTerm = "") {
  const tbody = document.getElementById("studentsTableBody");
  showLoading(tbody);

  try {
    const data = await fetchStudents(searchTerm);
    document.getElementById("totalCount").textContent = data.total;
    document.getElementById("searchCount").textContent = data.students.length;
    renderStudents(data.students, searchTerm);
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><h3>⚠️ Failed to load students</h3><p>${escapeHtml(err.message)}</p></div></td></tr>`;
    showToast("Failed to load students: " + err.message, "error");
  }
}

// ============================================================
// Modal helpers
// ============================================================

function openModal(id) {
  document.getElementById(id).style.display = "flex";
  document.body.style.overflow = "hidden";
}

function closeModal(id) {
  document.getElementById(id).style.display = "none";
  document.body.style.overflow = "";
}

// Close modal when clicking the backdrop
document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
  backdrop.addEventListener("click", (e) => {
    if (e.target === backdrop) closeModal(backdrop.id);
  });
});

// Escape key closes any open modal
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    ["studentModal", "detailModal", "confirmModal"].forEach(closeModal);
  }
});

// ============================================================
// Form validation
// ============================================================

function validateField(inputEl, errorEl, validator, message) {
  const valid = validator(inputEl.value);
  inputEl.classList.toggle("error", !valid);
  errorEl.classList.toggle("visible", !valid);
  if (!valid) errorEl.textContent = message;
  return valid;
}

function validateStudentForm() {
  const name   = document.getElementById("fieldName");
  const email  = document.getElementById("fieldEmail");
  const age    = document.getElementById("fieldAge");
  const course = document.getElementById("fieldCourse");

  const v1 = validateField(name,   document.getElementById("errName"),   (v) => v.trim().length >= 2, "Name must be at least 2 characters.");
  const v2 = validateField(email,  document.getElementById("errEmail"),  (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()), "Please enter a valid email address.");
  const v3 = validateField(age,    document.getElementById("errAge"),    (v) => { const n = Number(v); return Number.isInteger(n) && n >= 1 && n <= 120; }, "Age must be between 1 and 120.");
  const v4 = validateField(course, document.getElementById("errCourse"), (v) => v.trim().length >= 2, "Course must be at least 2 characters.");

  return v1 && v2 && v3 && v4;
}

function resetForm() {
  document.getElementById("studentForm").reset();
  document.getElementById("studentId").value = "";
  ["fieldName","fieldEmail","fieldAge","fieldCourse"].forEach((id) => {
    document.getElementById(id).classList.remove("error");
  });
  ["errName","errEmail","errAge","errCourse"].forEach((id) => {
    document.getElementById(id).classList.remove("visible");
  });
}

// ============================================================
// Add Student
// ============================================================

document.getElementById("addStudentBtn").addEventListener("click", () => {
  resetForm();
  document.getElementById("modalTitle").textContent = "Add Student";
  document.getElementById("submitStudentBtn").textContent = "Save Student";
  openModal("studentModal");
  document.getElementById("fieldName").focus();
});

document.getElementById("closeStudentModal").addEventListener("click", () => closeModal("studentModal"));
document.getElementById("cancelStudentModal").addEventListener("click", () => closeModal("studentModal"));

// ============================================================
// Submit (Add or Edit)
// ============================================================

document.getElementById("submitStudentBtn").addEventListener("click", async () => {
  if (!validateStudentForm()) return;

  const studentId = document.getElementById("studentId").value;
  const payload = {
    name:   document.getElementById("fieldName").value.trim(),
    email:  document.getElementById("fieldEmail").value.trim(),
    age:    Number(document.getElementById("fieldAge").value),
    course: document.getElementById("fieldCourse").value.trim(),
  };

  const btn = document.getElementById("submitStudentBtn");
  btn.disabled = true;
  btn.textContent = "Saving…";

  try {
    if (studentId) {
      await updateStudent(Number(studentId), payload);
      showToast("Student updated successfully!", "success");
    } else {
      await createStudent(payload);
      showToast("Student added successfully!", "success");
    }
    closeModal("studentModal");
    loadStudents(document.getElementById("searchInput").value.trim());
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Save Student";
  }
});

// ============================================================
// View, Edit, Delete – table event delegation
// ============================================================

document.getElementById("studentsTableBody").addEventListener("click", async (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  const id = Number(btn.dataset.id);

  // VIEW
  if (btn.classList.contains("view-btn")) {
    try {
      const s = await fetchStudent(id);
      document.getElementById("detailGrid").innerHTML = `
        <div class="detail-item"><div class="label">ID</div><div class="value">${s.id}</div></div>
        <div class="detail-item"><div class="label">Name</div><div class="value">${escapeHtml(s.name)}</div></div>
        <div class="detail-item"><div class="label">Email</div><div class="value"><a href="mailto:${escapeHtml(s.email)}">${escapeHtml(s.email)}</a></div></div>
        <div class="detail-item"><div class="label">Age</div><div class="value">${s.age}</div></div>
        <div class="detail-item"><div class="label">Course</div><div class="value"><span class="badge">${escapeHtml(s.course)}</span></div></div>
        <div class="detail-item"><div class="label">Created At</div><div class="value">${formatDate(s.created_at)}</div></div>
        ${s.document_key ? `<div class="detail-item" style="grid-column:1/-1"><div class="label">Document</div><div class="value"><code>${escapeHtml(s.document_key)}</code></div></div>` : ""}
      `;
      openModal("detailModal");
    } catch (err) {
      showToast("Failed to load student: " + err.message, "error");
    }
  }

  // EDIT
  if (btn.classList.contains("edit-btn")) {
    try {
      const s = await fetchStudent(id);
      resetForm();
      document.getElementById("studentId").value     = s.id;
      document.getElementById("fieldName").value     = s.name;
      document.getElementById("fieldEmail").value    = s.email;
      document.getElementById("fieldAge").value      = s.age;
      document.getElementById("fieldCourse").value   = s.course;
      document.getElementById("modalTitle").textContent   = "Edit Student";
      document.getElementById("submitStudentBtn").textContent = "Update Student";
      openModal("studentModal");
      document.getElementById("fieldName").focus();
    } catch (err) {
      showToast("Failed to load student: " + err.message, "error");
    }
  }

  // DELETE – open confirm dialog
  if (btn.classList.contains("delete-btn")) {
    const name = btn.dataset.name;
    document.getElementById("confirmMessage").innerHTML =
      `Are you sure you want to delete <strong>${escapeHtml(name)}</strong>? This action cannot be undone.`;
    document.getElementById("confirmDeleteBtn").dataset.id = id;
    openModal("confirmModal");
  }
});

// ============================================================
// Detail modal close buttons
// ============================================================
document.getElementById("closeDetailModal").addEventListener("click", () => closeModal("detailModal"));
document.getElementById("closeDetailBtn").addEventListener("click", () => closeModal("detailModal"));

// ============================================================
// Confirm Delete
// ============================================================

document.getElementById("closeConfirmModal").addEventListener("click", () => closeModal("confirmModal"));
document.getElementById("cancelDeleteBtn").addEventListener("click", () => closeModal("confirmModal"));

document.getElementById("confirmDeleteBtn").addEventListener("click", async () => {
  const id = Number(document.getElementById("confirmDeleteBtn").dataset.id);
  const btn = document.getElementById("confirmDeleteBtn");
  btn.disabled = true;
  btn.textContent = "Deleting…";

  try {
    await deleteStudent(id);
    showToast("Student deleted.", "success");
    closeModal("confirmModal");
    loadStudents(document.getElementById("searchInput").value.trim());
  } catch (err) {
    showToast("Delete failed: " + err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Delete";
  }
});

// ============================================================
// Search – debounced
// ============================================================

let searchTimer = null;
document.getElementById("searchInput").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => loadStudents(e.target.value.trim()), 300);
});

// ============================================================
// Initialise
// ============================================================

loadStudents();
