const preEmail = localStorage.getItem("pre_user_email");
if (preEmail) {
    document.getElementById("username").value = preEmail;
}

const loginBtn = document.getElementById("loginBtn");

loginBtn.addEventListener("click", async (e) => {
    e.preventDefault();

    const role = document.getElementById("role").value.trim();
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    if (!role || !username || !password) {
        alert("⚠️ الرجاء إدخال جميع البيانات");
        return;
    }

    loginBtn.disabled = true;

    try {
        const res = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ role, username, password })
        });

        const data = await res.json().catch(() => ({}));

        if (!res.ok) {
            alert(data.detail || "❌ فشل تسجيل الدخول، تحقق من البيانات والصلاحية");
            return;
        }

        if (data.access_token) {
            localStorage.setItem("auth_token", data.access_token);
        }
        localStorage.setItem("user_role", data.role || role);
        localStorage.setItem("user_name", data.username || username);

        window.location.href = "/dashboard";
    } catch (err) {
        alert("⚠️ تعذر الاتصال بالخادم أثناء تسجيل الدخول");
    } finally {
        loginBtn.disabled = false;
    }
});
