const preEmail = localStorage.getItem("pre_user_email");
if (preEmail) {
    document.getElementById("username").value = preEmail;
}

const loginBtn = document.getElementById("loginBtn");
let isSubmitting = false;

loginBtn.addEventListener("click", async (e) => {
    e.preventDefault();
    if (isSubmitting) return;

    const role = document.getElementById("role").value.trim();
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    if (!role || !username || !password) {
        alert("⚠️ الرجاء إدخال جميع البيانات");
        return;
    }

    isSubmitting = true;
    loginBtn.disabled = true;

    try {
        const body = new URLSearchParams({
            username,
            password,
            role,
        });

        const res = await fetch("/api/auth/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded",
            },
            credentials: "include",
            body,
        });

        const data = await res.json().catch(() => ({}));

        if (!res.ok) {
            const message = Array.isArray(data.detail)
                ? data.detail
                      .map((err) => `${(err.loc || []).join(".")}: ${err.msg}`)
                      .join("\n")
                : data.detail || "❌ فشل تسجيل الدخول، تحقق من البيانات والصلاحية";
            alert(message);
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
        isSubmitting = false;
        loginBtn.disabled = false;
    }
});
