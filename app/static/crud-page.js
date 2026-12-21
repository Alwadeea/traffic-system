window.initCrudPage = function initCrudPage(config) {
  const {
    endpoint,
    tbodyId,
    formId,
    modalId,
    openBtnId,
    closeBtnId,
    searchInputId,
    idField = "id",
    columns,
    searchFields,
    mapFormToPayload,
    mapItemToForm,
    onDataLoaded,
  } = config;

  let itemsCache = [];
  const tbody = document.getElementById(tbodyId);
  const form = document.getElementById(formId);
  const modal = document.getElementById(modalId);
  const searchInput = searchInputId ? document.getElementById(searchInputId) : null;

  function openModal(item = null) {
    if (form) form.reset();
    const hiddenId = form?.querySelector(`[name="${idField}"], #editId`);
    if (hiddenId) hiddenId.value = item ? item[idField] : "";
    if (item && typeof mapItemToForm === "function") mapItemToForm(item);
    if (modal) modal.style.display = "flex";
  }

  function closeModal() {
    if (modal) modal.style.display = "none";
  }

  function renderRows(rows) {
    if (!tbody) return;
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="${columns.length + 1}">لا توجد بيانات</td></tr>`;
      return;
    }

    tbody.innerHTML = rows
      .map((item) => {
        const cells = columns
          .map((col) => `<td>${typeof col === "function" ? col(item) : (item[col] ?? "-")}</td>`)
          .join("");

        return `
          <tr>
            ${cells}
            <td>
              <button type="button" class="edit" data-edit-id="${item[idField]}">تعديل</button>
              <button type="button" class="delete" data-del-id="${item[idField]}">حذف</button>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  async function loadItems() {
    const res = await fetch(endpoint, { credentials: "include" });
    if (res.status === 401) {
      window.location.href = "/login";
      return;
    }
    if (!res.ok) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="${columns.length + 1}">تعذر تحميل البيانات</td></tr>`;
      return;
    }
    itemsCache = await res.json();
    if (typeof onDataLoaded === "function") onDataLoaded(itemsCache);
    renderRows(itemsCache);
  }

  tbody?.addEventListener("click", async (e) => {
    const editId = e.target.dataset.editId;
    const delId = e.target.dataset.delId;

    if (editId) {
      const target = itemsCache.find((x) => String(x[idField]) === String(editId));
      if (target) openModal(target);
    }

    if (delId) {
      if (!confirm("تأكيد الحذف؟")) return;
      const res = await fetch(`${endpoint}/${delId}`, {
        method: "DELETE",
        credentials: "include",
      });
      if (res.ok) await loadItems();
      else alert("تعذر الحذف");
    }
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const hiddenId = form.querySelector(`[name="${idField}"], #editId`)?.value;
    const payload = mapFormToPayload();
    const url = hiddenId ? `${endpoint}/${hiddenId}` : endpoint;
    const method = hiddenId ? "PATCH" : "POST";

    const res = await fetch(url, {
      method,
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || "فشل الحفظ");
      return;
    }

    closeModal();
    await loadItems();
  });

  searchInput?.addEventListener("input", (e) => {
    const q = e.target.value.trim().toLowerCase();
    const filtered = itemsCache.filter((item) =>
      (searchFields || columns)
        .filter((f) => typeof f === "string")
        .some((f) => String(item[f] ?? "").toLowerCase().includes(q))
    );
    renderRows(filtered);
  });

  document.getElementById(openBtnId)?.addEventListener("click", () => openModal());
  document.getElementById(closeBtnId)?.addEventListener("click", closeModal);
  document.addEventListener("DOMContentLoaded", loadItems);
};
