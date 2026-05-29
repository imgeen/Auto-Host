from flask import Flask, render_template, request
import subprocess
import os
import re
import sys
import time

app = Flask(__name__)
UPLOAD_FOLDER = 'hosted_apps'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def install_missing_packages(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        imports = re.findall(r'^\s*(?:import|from)\s+([a-zA-Z0-9_]+)', content, re.MULTILINE)
        extracted_packages = set(imports)
        
        built_in = {
            'os', 'sys', 'time', 're', 'math', 'random', 'json', 'subprocess', 
            'datetime', 'collections', 'hashlib', 'threading', 'logging', 
            'string', 'io', 'tokenize', 'concurrent', 'difflib', 'abc', 
            'typing', 'base64', 'urllib', 'ast', 'shutil', 'inspect'
        }
        
        package_mapping = {
            'google': 'google-generativeai',
            'bs4': 'beautifulsoup4',
            'telebot': 'pyTelegramBotAPI',
            'PIL': 'Pillow'
        }
        
        for package in extracted_packages:
            if package in built_in:
                continue
            pip_name = package_mapping.get(package, package)
            print(f"[⚙️] جاري فحص وتثبيت المكتبة: {pip_name} ...")
            subprocess.run([sys.executable, "-m", "pip", "install", pip_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
    except Exception as e:
        print(f"خطأ أثناء فحص المكتبات: {e}")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    if 'py_file' not in request.files: return "لم يتم إرسال ملف."
    file = request.files['py_file']
    if file.filename == '': return "لم تختار ملفاً."
    
    if file and file.filename.endswith('.py'):
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(file_path)
        
        # 1. تثبيت المكتبات الناقصة
        install_missing_packages(file_path)
        
        # 2. تشغيل تجريبي للملف لفحصه هل يشتغل بنجاح؟
        try:
            # تشغيل الملف ومراقبة الأخطاء
            process = subprocess.Popen(
                [sys.executable, file_path], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE,
                text=True
            )
            
            # ننتظر ثانيتين لنرى هل سيموت التطبيق فوراً بسبب خطأ أم يستمر بالعمل؟
            time.sleep(2)
            
            # فحص حالة العملية
            poll = process.poll()
            
            if poll is not None and poll != 0:
                # إذا توقف الملف وكان هناك رمز خطأ (يعني فشل التشغيل)
                errors = process.stderr.read()
                return f"""
                <body style="font-family:sans-serif; text-align:center; background:#f0f2f5; padding-top:80px; direction:rtl;">
                    <div style="background:white; padding:30px; display:inline-block; border-radius:12px; box-shadow:0 4px 15px rgba(0,0,0,0.1); max-width:500px; width:90%;">
                        <h3 style="color:#dc3545;">❌ فشل تشغيل الملف!</h3>
                        <p>الملف <b>{file.filename}</b> تم رفعه ولكن لم يشتغل بسبب خطأ برمجي بداخل الكود.</p>
                        <div style="background:#f8d7da; color:#721c24; padding:15px; border-radius:6px; text-align:left; font-family:monospace; white-space:pre-wrap; direction:ltr; font-size:13px; max-height:200px; overflow-y:auto;">
                            {errors}
                        </div>
                        <a href="/" style="display:inline-block; margin-top:20px; padding:10px 20px; background:#6c757d; color:white; text-decoration:none; border-radius:6px; font-weight:bold;">الرجوع للمحاولة مجدداً</a>
                    </div>
                </body>
                """
            
            # إذا استمر بالعمل أو انتهى بنجاح بدون أخطاء (poll هو None أو 0)
            return f"""
            <body style="font-family:sans-serif; text-align:center; background:#f0f2f5; padding-top:80px; direction:rtl;">
                <div style="background:white; padding:30px; display:inline-block; border-radius:12px; box-shadow:0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color:#28a745;">🎉 تم الرفع والتشغيل بنجاح!</h3>
                    <p>الملف <b>{file.filename}</b> يعمل الآن كإستضافة في الخلفية بدون أي مشاكل مستقرة.</p>
                    <a href="/" style="display:inline-block; margin-top:15px; padding:10px 20px; background:#007bff; color:white; text-decoration:none; border-radius:6px; font-weight:bold;">رجوع للموقع</a>
                </div>
            </body>
            """
        except Exception as e:
            return f"حدث خطأ غير متوقع في السيرفر: {str(e)}"
            
    return "مسموح بملفات .py فقط"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8087)
