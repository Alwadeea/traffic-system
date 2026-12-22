from fastapi import FastAPI, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os
from datetime import datetime

from app.database import engine, get_db
from app import models
from app.api.routes import router as api_router
from app.auth import get_current_user
from app import endp_ai as ai

from fastapi.responses import HTMLResponse, RedirectResponse

# إنشاء الجداول في قاعدة البيانات

app = FastAPI(
    title="نظام المرور الذكي",
    description="نظام إدارة وتحليل المخالفات المرورية باستخدام الذكاء الاصطناعي",
    version="1.0.0"
)

app.include_router(ai.router)

models.Base.metadata.create_all(bind=engine)

# إعداد CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# إعداد الملفات الثابتة
app.mount("/static", StaticFiles(directory="."), name="static")

# إعداد القوالب
templates = Jinja2Templates(directory=".")

# تضمين نقاط النهاية API
app.include_router(api_router, prefix="/api")

# ============ Middleware للتحقق من المصادقة ============
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # قائمة الصفحات التي لا تحتاج إلى مصادقة
    public_pages = ["/", "/login", "/payment", "/api/auth/login", "/api/auth/init_admin", "/api/health"]
    
    # إذا كانت الصفحة عامة، تابع بدون تحقق
    if request.url.path in public_pages or request.url.path.startswith("/static/"):
        return await call_next(request)
    
    # التحقق من وجود token في cookies أو headers
    token = request.cookies.get("access_token") or request.headers.get("Authorization")
    
    if not token:
        # إذا لم يكن هناك token، توجيه إلى صفحة تسجيل الدخول
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=401,
                content={"detail": "Not authenticated"}
            )
        return RedirectResponse(url="/login")
    
    return await call_next(request)

# ============ نقاط نهاية الصفحات الرئيسية ============

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """الصفحة الرئيسية"""
    return templates.TemplateResponse(
        request=request,
        name="posss.html",
        context={"current_year": datetime.now().year},
    )

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """صفحة تسجيل الدخول"""
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"current_year": datetime.now().year},
    )

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, current_user: dict = Depends(get_current_user)):
    """لوحة التحكم"""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
            "current_month": datetime.now().strftime("%B %Y"),
        },
    )


@app.get("/services")
async def services_redirect():
    return RedirectResponse(url="/show", status_code=307)

@app.get("/show", response_class=HTMLResponse)
async def show_page(request: Request, current_user: dict = Depends(get_current_user)):
    return templates.TemplateResponse(
        request=request,
        name="show.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/cameras", response_class=HTMLResponse)
async def cameras_page(request: Request, current_user: dict = Depends(get_current_user)):
    """صفحة الكاميرات"""
    return templates.TemplateResponse(
        request=request,
        name="camera.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/vehicles", response_class=HTMLResponse)
async def vehicles_page(request: Request, current_user: dict = Depends(get_current_user)):
    """صفحة المركبات"""
    return templates.TemplateResponse(
        request=request,
        name="cars.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/add-vehicle", response_class=HTMLResponse)
async def add_vehicle_page(request: Request, current_user: dict = Depends(get_current_user)):
    """تسجيل مركبة جديدة"""
    return templates.TemplateResponse(
        request=request,
        name="add-vehicle.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/violations", response_class=HTMLResponse)
async def violations_page(request: Request, current_user: dict = Depends(get_current_user)):
    """صفحة المخالفات"""
    return templates.TemplateResponse(
        request=request,
        name="violations.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/analysis", response_class=HTMLResponse)
async def analysis_page(request: Request, current_user: dict = Depends(get_current_user)):
    """تحليلات البيانات"""
    return templates.TemplateResponse(
        request=request,
        name="analysis.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/users", response_class=HTMLResponse)
async def users_page(request: Request, current_user: dict = Depends(get_current_user)):
    """إدارة المستخدمين"""
    return templates.TemplateResponse(
        request=request,
        name="user.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/files", response_class=HTMLResponse)
async def files_page(request: Request, current_user: dict = Depends(get_current_user)):
    """إدارة الملفات"""
    return templates.TemplateResponse(
        request=request,
        name="fills.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/inspection", response_class=HTMLResponse)
async def inspection_page(request: Request, current_user: dict = Depends(get_current_user)):
    """نقاط التفتيش"""
    return templates.TemplateResponse(
        request=request,
        name="inspection.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/statistics", response_class=HTMLResponse)
async def statistics_page(request: Request, current_user: dict = Depends(get_current_user)):
    """الإحصائيات"""
    return templates.TemplateResponse(
        request=request,
        name="statistics.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/map", response_class=HTMLResponse)
async def map_page(request: Request, current_user: dict = Depends(get_current_user)):
    """الخرائط"""
    return templates.TemplateResponse(
        request=request,
        name="map.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/prediction", response_class=HTMLResponse)
async def prediction_page(request: Request, current_user: dict = Depends(get_current_user)):
    """التنبؤات"""
    return templates.TemplateResponse(
        request=request,
        name="prediction.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request, current_user: dict = Depends(get_current_user)):
    """الإعدادات"""
    return templates.TemplateResponse(
        request=request,
        name="stting.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/add-admin", response_class=HTMLResponse)
async def add_admin_page(request: Request, current_user: dict = Depends(get_current_user)):
    """إنشاء مستخدم جديد"""
    return templates.TemplateResponse(
        request=request,
        name="adddadm.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/patrols", response_class=HTMLResponse)
async def patrols_page(request: Request, current_user: dict = Depends(get_current_user)):
    """إدارة الدوريات"""
    return templates.TemplateResponse(
        request=request,
        name="patrols.html",
        context={
            "user": current_user,
            "current_year": datetime.now().year,
        },
    )

@app.get("/payments", response_class=HTMLResponse)
@app.get("/bases", response_class=HTMLResponse)
@app.get("/payment", response_class=HTMLResponse)
async def payments_page(request: Request):
    """نظام الدفع"""
    return templates.TemplateResponse(
        request=request,
        name="bases.html",
        context={
            "current_year": datetime.now().year,
        },
    )
# ============ مسارات توافق لروابط .html القديمة ============
HTML_REDIRECTS = {
    "/index.html": "/dashboard",
    "/camera.html": "/cameras",
    "/cars.html": "/vehicles",
    "/car.html": "/vehicles",
    "/add-vehicle.html": "/add-vehicle",
    "/violations.html": "/violations",
    "/analysis.html": "/analysis",
    "/user.html": "/users",
    "/login.html": "/login",
    "/fills.html": "/files",
    "/inspection.html": "/inspection",
    "/statistic.html": "/statistics",
    "/map.html": "/map",
    "/prediction.html": "/prediction",
    "/stting.html": "/settings",
    "/adddadm.html": "/add-admin",
    "/patrols.html": "/patrols",
    "/bases.html": "/payment",
    "/posss.html": "/",
}

@app.get("/{html_page}.html")
async def redirect_html_pages(html_page: str):
    target = HTML_REDIRECTS.get(f"/{html_page}.html")
    if target:
        return RedirectResponse(url=target, status_code=307)
    return JSONResponse(status_code=404, content={"detail": "Not Found"})
# ============ API للملفات الثابتة ============

@app.get("/api/config")
async def get_config():
    """الحصول على إعدادات التطبيق"""
    return {
        "app_name": "نظام المرور الذكي",
        "version": "1.0.0",
        "api_version": "v1",
        "support_email": "support@traffic.gov.sd",
        "support_phone": "1990"
    }

@app.get("/api/sidebar/menu")
async def get_sidebar_menu(current_user: dict = Depends(get_current_user)):
    """الحصول على قائمة القائمة الجانبية"""
    menu_items = [
        {"name": "الرئيسية", "icon": "🏠", "url": "/", "active": False},
        {"name": "لوحة التحكم", "icon": "📊", "url": "/dashboard", "active": True},
        {"name": "المركبات", "icon": "🚗", "url": "/vehicles", "active": False},
        {"name": "تسجيل مركبة جديدة", "icon": "📄", "url": "/add-vehicle", "active": False},
        {"name": "المخالفات", "icon": "⚠", "url": "/violations", "active": False},
        {"name": "تحليلات البيانات", "icon": "📊", "url": "/analysis", "active": False},
        {"name": "المستخدمين", "icon": "🧍‍♂", "url": "/users", "active": False},
        {"name": "إدارة الملفات", "icon": "📁", "url": "/files", "active": False},
        {"name": "نقاط التفتيش", "icon": "📍", "url": "/inspection", "active": False},
        {"name": "الإحصائيات", "icon": "📈", "url": "/statistics", "active": False},
        {"name": "الخرائط", "icon": "🗺", "url": "/map", "active": False},
        {"name": "التنبؤات", "icon": "⚡", "url": "/prediction", "active": False},
        {"name": "كاميرات المراقبة", "icon": "🎥", "url": "/cameras", "active": False},
        {"name": "الإعدادات", "icon": "⚙", "url": "/settings", "active": False},
    ]
    
    # إضافة عناصر القائمة بناءً على صلاحيات المستخدم
    role = (
        current_user.get("role")
        if isinstance(current_user, dict)
        else getattr(current_user, "role", None)
    )
    if role == "admin":
        menu_items.append({"name": "إضافة مدير", "icon": "👑", "url": "/add-admin", "active": False})
    
    menu_items.append({"name": "تسجيل الخروج", "icon": "🔐", "url": "/logout", "active": False})
    
    return menu_items

@app.get("/logout")
async def logout():
    """تسجيل الخروج"""
    response = RedirectResponse(url="/login")
    response.delete_cookie("access_token")
    return response

# ============ نقطة بدء التشغيل ============

@app.on_event("startup")
async def startup_event():
    """الأحداث التي تنفذ عند بدء التشغيل"""
    print("🚀 بدء تشغيل نظام المرور الذكي...")
    print("📊 قاعدة البيانات: متصلة")
    print("🌐 الخادم: جاهز على http://localhost:8000")
    print("📱 API: متاح على http://localhost:8000/docs")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
