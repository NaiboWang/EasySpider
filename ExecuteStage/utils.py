# 工具库
import csv
import datetime
import io
import json
import os
import sys
import re
import time
import uuid
import tempfile
from bs4 import BeautifulSoup
# import keyboard
from openpyxl import Workbook, load_workbook
# import pandas as pd
# import xlsxwriter
import requests
from urllib.parse import unquote, urlparse, urlsplit
import pymysql
from lxml import etree
import smtplib
from email.mime.text import MIMEText
from email.header import Header
import urllib.request
import base64

def send_email(config):
    """
    发送邮件的函数。

    :param config: 包含邮件配置信息的字典。
    """
    # 校验配置信息是否完整
    # required_keys = ["host", "port", "username", "password", "from", "to", "subject", "content"]
    # missing_keys = [key for key in required_keys if key not in config]
    # if missing_keys:
    #     raise ValueError(f"邮件配置缺少必要的键: {', '.join(missing_keys)}")
    try:
        print("正在发送邮件到：" + config['to'])
        message = MIMEText(config['content'], 'plain', 'utf-8')
        message['From'] = Header(f"{config['username'].split('@')[0]} <{config['username']}>")
        to_name_list = []
        for address in config['to'].split(','):
            address = address.strip()
            name = address.split('@')[0]
            to_name_list.append(f"{name} <{address}>")
        to_name_list = ', '.join(to_name_list)
        message['To'] = Header(to_name_list)
        message['Subject'] = Header(config['subject'], 'utf-8')
        # 使用SSL加密方式连接邮件服务器
        smtp_server = smtplib.SMTP_SSL(config['host'], config['port'])
        smtp_server.login(config['username'], config['password'])
        to_address_list = config['to'].split(',')
        smtp_server.sendmail(config['username'], to_address_list, message.as_string())
        print("邮件发送成功|Email sent successfully")
    except Exception as e:
        print(f"无法发送邮件，发生错误：{e}")
        print(f"Failed to send email, error: {e}")
    finally:
        try:
            smtp_server.quit()
        except:
            pass
  
def rename_downloaded_file(download_dir, stop_event):
    original_files = set(os.listdir(download_dir))

    while not stop_event.is_set():
        files = os.listdir(download_dir)
        for file in files:
            if file in original_files:
                continue  # 跳过原始文件和已重命名的文件

            full_path = os.path.join(download_dir, file)

            if not full_path.endswith('.crdownload') and not full_path.endswith('.htm') and not full_path.endswith('.html') and not full_path.startswith('esfile_'):
                new_name = "esfile_" + file.split('/')[-1] + '_' + str(uuid.uuid4()) + '_' + file.split('/')[-1]
                new_path = os.path.join(download_dir, new_name)
                try:
                    os.rename(full_path, new_path)
                    original_files.add(new_name)  # 记录新文件名以避免再次重命名
                    print(f"文件已重命名为|File has been renamed to: {new_path}")
                except:
                    print("文件重命名失败|File rename failed")

        time.sleep(1)  # 每一秒检查一次
        # print("下载文件重命名监控中，请等待...|Download file rename monitoring, please wait...")
    print("下载文件重命名监控已停止。|Download file rename monitoring has stopped.")

def is_valid_url(url):
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False


def lowercase_tags_in_xpath(xpath):
    return re.sub(r"([A-Z]+)(?=[\[\]//]|$)", lambda x: x.group(0).lower(), xpath)

# 提取HTML中的文本内容
def extract_text_from_html(html_content):
    soup = BeautifulSoup(html_content, 'lxml') # 使用lxml作为解析器
    for script in soup(["script", "style"]): # 去除脚本和样式内容
        script.extract()
    for p_tag in soup.find_all("p"):
        p_tag.append(soup.new_tag("br")) # 在每个p标签后添加br标签
        p_tag.append("\n") # 在每个p标签后添加换行符
    text = soup.get_text()
    return text

# 将文本按照行分割并去除额外空白
def split_text_by_lines(text):
    lines = text.splitlines()
    lines = [line.strip() for line in lines if line.strip()]  # 去除空行和首尾空格
    return "\n".join(lines)

def on_press_creator(press_time, event):
    def on_press(key):
        try:
            if key.char == press_time["pause_key"]:
                if press_time["is_pressed"] == False:  # 没按下p键时，记录按下p键的时间
                    press_time["duration"] = time.time()
                    press_time["is_pressed"] = True
                else:  # 按下p键时，判断按下p键的时间是否超过2.5秒
                    duration = time.time() - press_time["duration"]
                    if duration > 2:
                        if event._flag == False:
                            print("任务执行中，长按" + press_time["pause_key"] + "键暂停执行。")
                            print("Task is running, long press '" + press_time["pause_key"] + "' to pause.")
                            # 设置Event的值为True，使得线程b可以继续执行
                            event.set()
                        else:
                            # 设置Event的值为False，使得线程b暂停执行
                            print("任务已暂停，长按" + press_time["pause_key"] + "键继续执行...")
                            print("Task paused, long press '" + press_time["pause_key"] + "' to continue...")
                            event.clear()
                        press_time["duration"] = time.time()
                        press_time["is_pressed"] = False
                    # print("按下p键时间：", press_time["duration"])
        except:
            pass
    return on_press


def on_release_creator(event, press_time):
    def on_release(key):
        try:
            # duration = time.time() - press_time["duration"]
            # # print("松开p键时间：", time.time(), "Duration: ", duration)
            # if duration > 2.5 and key.char == 'p':
            #     if event._flag == False:
            #         print("任务执行中，按p键暂停执行。")
            #         print("Task is running, press 'p' to pause.")
            #         # 设置Event的值为True，使得线程b可以继续执行
            #         event.set()
            #     else:
            #         # 设置Event的值为False，使得线程b暂停执行
            #         print("任务已暂停，按p键继续执行...")
            #         print("Task paused, press 'p' to continue...")
            #         event.clear()
            #     press_time["duration"] = time.time()
            press_time["is_pressed"] = False
        except:
            pass
    return on_release


# def check_pause(key, event):
#     while True:
#         if keyboard.is_pressed(key):  # 按下p键，暂停程序
#             if event._flag == False:
#                 print("任务执行中，长按p键暂停执行。")
#                 print("Task is running, long press 'p' to pause.")
#                 # 设置Event的值为True，使得线程b可以继续执行
#                 event.set()
#             else:
#                 # 设置Event的值为False，使得线程b暂停执行
#                 print("任务已暂停，长按p键继续执行...")
#                 print("Task paused, press 'p' to continue...")
#                 event.clear()
#         time.sleep(1)  # 每秒检查一次

def detect_optimizable(param, ignoreWaitElement=True, waitElement=""):
    try:
        splitLine = param["splitLine"]
    except:
        param["splitLine"] = 0
    if param["beforeJS"] == "" and param["afterJS"] == "" and param["contentType"] <= 1 and param["splitLine"] == 0:
        if param["nodeType"] <= 2:
            if ignoreWaitElement or waitElement == "":
                return True
            else:
                return False
        elif param["nodeType"] == 4: # 如果是图片
            if param["downloadPic"]:
                return False
            else:
                return True
    else:
        return False



# File extensions for image media types, used when the URL has no image extension.
IMAGE_EXTENSIONS = {
    'image/avif': '.avif',
    'image/bmp': '.bmp',
    'image/gif': '.gif',
    'image/jpeg': '.jpg',
    'image/png': '.png',
    'image/svg+xml': '.svg',
    'image/tiff': '.tif',
    'image/vnd.microsoft.icon': '.ico',
    'image/webp': '.webp',
    'image/x-icon': '.ico',
}
# Extensions that already mark a file name as an image.
IMAGE_SUFFIXES = set(IMAGE_EXTENSIONS.values()) | {
    '.apng', '.heic', '.heif', '.jfif', '.jpe', '.jpeg', '.jxl', '.svgz', '.tiff',
}


def _image_extension(media_type):
    """Return the extension for an image media type, or '' if it is unknown."""
    media_type = (media_type or '').split(';', 1)[0].strip().lower()
    return IMAGE_EXTENSIONS.get(media_type, '')


def _image_file_name(url, default_extension=''):
    """Build a portable basename without changing the URL used for the request.

    default_extension is added when the URL path does not end with an image
    extension of its own.
    """
    # Split before decoding so an encoded slash cannot create a subdirectory.
    file_name = unquote(urlsplit(url).path.rsplit('/', 1)[-1])
    file_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', file_name).rstrip(' .')
    if not file_name:
        file_name = 'image'
    # Windows also reserves device names when followed by an extension. The
    # UUID appears after that first extension, so it does not make them safe.
    device_name = file_name.split('.', 1)[0].rstrip(' ').upper()
    if re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³]', device_name):
        file_name = '_' + file_name

    stem, extension = os.path.splitext(file_name)
    # Image extensions are short. Treat an excessively long suffix as the stem.
    if len(extension.encode('utf-8')) > 16:
        stem, extension = file_name, ''
    if default_extension and extension.lower() not in IMAGE_SUFFIXES:
        # For example "a1b2c3", "show.php" or "photo.jpg!small".
        stem, extension = stem + extension, default_extension
    # The final name repeats this basename around a 36-character UUID. Limiting
    # each copy to 80 UTF-8 bytes keeps the whole component below 200 bytes,
    # leaving room for the directory on Windows and retaining the extension.
    stem_budget = 80 - len(extension.encode('utf-8'))
    stem = stem.encode('utf-8')[:stem_budget].decode('utf-8', errors='ignore')
    return (stem + extension).rstrip(' .') or 'image'


def download_image(browser, url, save_directory, element=None):
    # 定义浏览器头信息
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    if url.startswith("data:image"):
        base64_data = url.split(",")[1]
        image_data = base64.b64decode(base64_data)
        # 提取文件名
        media_type = url[len("data:"):].split(",", 1)[0].split(";", 1)[0]
        file_name = str(uuid.uuid4()) + (_image_extension(media_type) or '.png')
        # 构建保存路径
        save_path = os.path.join(save_directory, file_name)
        # 保存图片到本地
        with open(save_path, 'wb') as file:
            file.write(image_data)
        browser.print_and_log("图片已成功下载到:", save_path)
        browser.print_and_log(
            "The image has been successfully downloaded to:", save_path)
    elif is_valid_url(url):
        try:
            # 发送 GET 请求获取图片数据，加载浏览器的cookies
            s = requests.session()
            cookies = browser.browser.get_cookies()
            for cookie in cookies:
                s.cookies.set(cookie['name'], cookie['value'])
            response = s.get(url, headers=headers)
            # Many image URLs have no extension: use the type the server sent.
            # If the request failed, the fallback below usually saves an
            # element screenshot, which is a PNG.
            if response.status_code == requests.codes.ok:
                default_extension = _image_extension(response.headers.get('Content-Type'))
            else:
                default_extension = '.png'

            # 提取文件名
            file_name = _image_file_name(url, default_extension)

            # 生成唯一的新文件名
            new_file_name = file_name + '_' + \
                str(uuid.uuid4()) + '_' + file_name

            # 构建保存路径
            save_path = os.path.join(save_directory, new_file_name)
            # 检查响应状态码是否为成功状态
            if response.status_code == requests.codes.ok:
                # 保存图片到本地
                with open(save_path, 'wb') as file:
                    file.write(response.content)
                browser.print_and_log("图片已成功下载到:", save_path)
                browser.print_and_log(
                    "The image has been successfully downloaded to:", save_path)
            else:
                # browser.print_and_log(f"直接下载图片失败，状态码为:{response.status_code}，尝试使用Selenium下载图片...")
                # browser.print_and_log(
                    # f"Failed to download image directly, status code is: {response.status_code}, try to download image using Selenium...")
                JS = "var xhr = new XMLHttpRequest(); xhr.open('GET', '" + url +"', true); xhr.responseType = 'blob'; xhr.onload = function() {var reader = new FileReader(); reader.readAsDataURL(xhr.response); reader.onloadend = function() { var base64data = reader.result;}}; xhr.send();"""
                base64data = browser.browser.execute_script(JS)
                if base64data:
                    image_data = base64data.b64decode(base64data.split(",")[1])
                    with open(save_path, 'wb') as file:
                        file.write(image_data)
                    browser.print_and_log("图片已成功下载到:", save_path)
                    browser.print_and_log(
                        "The image has been successfully downloaded to:", save_path)
                else:
                    browser.print_and_log("下载图片失败，只能使用元素截图功能下载图片。")
                    browser.print_and_log("Failed to download image, can only download image using element screenshot function.")
                    # 使用元素截图功能下载图片
                    try:
                        element.screenshot(save_path)
                        browser.print_and_log("图片截图已保存到:", save_path)
                        browser.print_and_log(
                            "The image screenshot has been saved to:", save_path)
                    except Exception as e:
                        browser.print_and_log("下载图片失败|Error downloading image: ", e)
        except Exception as e:
            browser.print_and_log("下载图片失败|Error downloading image: ", e)
    else:
        browser.print_and_log("下载图片失败，请检查此图片链接是否有效:", url)
        browser.print_and_log(
            "Failed to download image, please check if this image link is valid:", url)


def get_output_code(output):
    try:
        if output.find("rue") != -1:  # 如果返回值中包含true
            code = 1
        else:
            code = int(output)
    except:
        code = 0
    return code

# 判断字段是否为空


def isnotnull(s):
    return len(s) != 0


def safe_print(*values, sep=" ", end="\n", file=None, flush=False):
    """Keep console encoding limitations from interrupting data extraction."""
    stream = sys.stdout if file is None else file
    if stream is None:
        return
    # Format once: retrying print's individual writes can duplicate a prefix.
    message = io.StringIO()
    print(*values, sep=sep, end=end, file=message)
    text = message.getvalue()
    try:
        stream.write(text)
    except UnicodeEncodeError as error:
        encoding = getattr(stream, "encoding", None) or error.encoding
        stream.write(text.encode(encoding, errors="backslashreplace").decode(encoding))
    if flush:
        stream.flush()


def new_line(outputParameters, maxViewLength, record):
    line = []
    i = 0
    for value in outputParameters.values():
        line.append(value)
        if record[i]:
            safe_print(value[:maxViewLength], " ", end="")
        i += 1
    safe_print("")
    return line


def write_to_csv(file_name, data, record):
    with open(file_name, 'a', encoding='utf-8-sig', newline="") as f:
        f_csv = csv.writer(f)
        for line in data:
            to_write = []
            for i in range(len(line)):
                if record[i]:
                    to_write.append(line[i])
            f_csv.writerow(to_write)
        f.close()

def _substitute_fields_as_python_literal(text, outputParameters):
    """Replace Field["x"] tokens inside a Python expression with safe repr() literals.

    Scraped values are user-controlled and must NEVER be interpolated as raw
    source code into an eval() expression — that is arbitrary code execution
    (CWE-95). Wrapping the value with repr() turns the substitution into a
    well-formed Python string literal that cannot break out of its quoting.
    """
    field_pat = re.compile(r'Field\["([^"]+)"\]')
    return field_pat.sub(
        lambda m: repr(str(outputParameters.get(m.group(1), ''))),
        text,
    )


def _substitute_fields_as_js_literal(text, outputParameters):
    """Replace Field["x"] tokens inside a JS snippet with safe json.dumps() literals.

    The JS("...") feature executes the resulting snippet inside the browser. If
    scraped Field values are pasted directly into the snippet they can break
    out of the surrounding string literal and inject arbitrary JS (CWE-95 in
    the page/extension context). json.dumps produces a JSON string literal
    that is also a valid, safely-escaped JS string literal.
    """
    field_pat = re.compile(r'Field\["([^"]+)"\]')
    return field_pat.sub(
        lambda m: json.dumps(str(outputParameters.get(m.group(1), ''))),
        text,
    )


def replace_field_values(orginal_text, outputParameters, browser=None):
    """Expand Field["x"] / eval("...") / JS("...") templates safely.

    Field["x"] expansions outside of eval()/JS() calls are inserted as plain
    text. Field["x"] expansions *inside* eval()/JS() calls are inserted as
    properly escaped Python/JS string literals so that scraped page content
    cannot escape the surrounding quotes and execute arbitrary code.
    """
    field_pattern = r'Field\["([^"]+)"\]'
    try:
        # Operate on the ORIGINAL template first so we can tell which Field
        # references live inside eval()/JS() calls (and therefore need to be
        # escaped as string literals) versus those that are plain text.
        working_text = orginal_text
        if re.search(r'eval\(', working_text, re.IGNORECASE):
            working_text = working_text.replace("self.", "browser.")
            eval_call_pattern = re.compile(r'(?i)eval\("(.+?)"\)')
            while True:
                match = eval_call_pattern.search(working_text)
                if not match:
                    break
                # Substitute Field["x"] inside the eval body using repr() so
                # that scraped content becomes a safe Python string literal.
                expr = _substitute_fields_as_python_literal(
                    match.group(1), outputParameters)
                eval_replaced_text = str(eval(expr))  # noqa: S307 - documented feature, scraped inputs are escaped above
                working_text = working_text.replace(
                    match.group(0), eval_replaced_text)
        if re.search(r'JS\(', working_text, re.IGNORECASE):
            working_text = working_text.replace("self.", "browser.")
            js_call_pattern = re.compile(r'(?i)JS\("(.+?)"\)')
            while True:
                match = js_call_pattern.search(working_text)
                if not match:
                    break
                snippet = _substitute_fields_as_js_literal(
                    match.group(1), outputParameters)
                JS_replaced_text = str(browser.browser.execute_script(snippet))
                working_text = working_text.replace(
                    match.group(0), JS_replaced_text)
        # Finally expand any remaining Field["x"] tokens as plain text.
        replaced_text = re.sub(
            field_pattern,
            lambda match: str(outputParameters.get(match.group(1), '')),
            working_text,
        )
    except Exception as e:
        print("eval替换失败，请检查eval语句是否正确。| Failed to replace eval, please check if the eval statement is correct.")
        print(e)
        replaced_text = orginal_text
    return replaced_text


def readCode(code):
    if code.startswith("outside:"):
        file_name = os.path.join(os.path.abspath("./"), code[8:])
        with open(file_name, 'r', encoding='utf-8-sig') as file_obj:
            code = file_obj.read()
    return code

def write_to_json(file_name, data, types, record, keys):
    keys = list(keys)
    # Prepare empty list for data
    data_to_write = []
    # Transform data and append to list
    for line in data:
        to_write = {}
        for i in range(len(line)):
            if types[i] == "int" or types[i] == "bigInt":
                try:
                    line[i] = int(line[i])
                except:
                    line[i] = 0
            elif types[i] == "double":
                try:
                    line[i] = float(line[i])
                except:
                    line[i] = 0.0
            if record[i]:
                to_write.update({keys[i]: line[i]})
        data_to_write.append(to_write)

    try:
        # read data from JSON
        with open(file_name, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
    except FileNotFoundError:
        json_data = []

    if not isinstance(json_data, list):
        raise ValueError("JSON output must contain an array: %s" % file_name)
    json_data.extend(data_to_write)

    # Replace only after serialization succeeds; keep the original on failure.
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
                mode='w', encoding='utf-8',
                dir=os.path.dirname(os.path.abspath(file_name)),
                prefix='.easyspider-json-', suffix='.tmp', delete=False) as f:
            temporary_path = f.name
            json.dump(json_data, f, ensure_ascii=False)
        os.replace(temporary_path, file_name)
    finally:
        if temporary_path is not None and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def write_to_excel(file_name, data, types, record):
    # 首先，检查文件是否存在来决定是否处理第一行
    # first = not os.path.exists(file_name)

    # # 准备新数据
    # new_data = pd.DataFrame(data)

    # # 如果不是第一行（即文件已存在），对数据应用类型转换
    # if not first:
    #     for i, col_type in enumerate(types):
    #         if col_type == "int" or col_type == "bigInt":
    #             try:
    #                 new_data[i] = pd.to_numeric(new_data[i], errors='coerce').astype(int)
    #             except:
    #                 new_data[i] = pd.to_numeric("0", errors='coerce').astype(int)
    #         elif col_type == "double":
    #             try:
    #                 new_data[i] = pd.to_numeric(new_data[i], errors='coerce')(0.0)
    #             except:
    #                 new_data[i] = pd.to_numeric("0.0", errors='coerce').astype(float)
    # # 根据 record 筛选列
    # new_data = new_data.loc[:, record]

    # # 如果文件存在，则读取现有数据并追加新数据
    # if first:
    #     combined_data = new_data
    # else:
    #     # 使用 Pandas 读取现有数据
    #     existing_data = pd.read_excel(file_name)
    #     # 合并现有数据与新数据
    #     combined_data = pd.concat([existing_data, new_data], ignore_index=True)

    # # 将合并后的数据写入 Excel
    # combined_data.to_excel(file_name, index=False, engine='openpyxl')

    # existing_data = []
    # first = True
    # # 检查文件是否存在
    # if os.path.exists(file_name):
    #     # 使用 openpyxl 读取现有数据
    #     workbook = load_workbook(file_name, read_only=True)
    #     sheet = workbook.active
    #     # 读取已有行数
    #     num_rows = sheet.max_row
    #     if num_rows > 5000:
    #         print("Excel文件中的数据行数超过5000行，过多的行数将会导致追加模式写入数据速度变慢，建议更换为CSV文件或MySQL数据库存储数据。正在读取数据，请稍等...")
    #         print("The number of rows in the Excel file exceeds 5000, too many rows will cause the speed of writing data in append mode to slow down, it is recommended to replace it with CSV file or MySQL database to store data. Reading data, please wait...")
    #     # existing_data = [[sheet.cell(row=i, column=j).value for j in range(1, sheet.max_column + 1)] for i in range(1, sheet.max_row + 1)]
    #     for i in range(1, sheet.max_row + 1):
    #         row_data = []
    #         if num_rows > 5000 and i % 500 == 0:
    #             print(f"正在读取第{i}/{num_rows}行的数据...")
    #             print(f"Reading data of row {i}/{num_rows}...")
    #         for j in range(1, sheet.max_column + 1):
    #             cell = sheet.cell(row=i, column=j).value
    #             if cell is None:
    #                 cell = ""
    #             row_data.append(cell)
    #         existing_data.append(row_data)
    #     first = False  # 如果文件存在，首行不再是标题行

    # # 使用 xlsxwriter 创建新文件
    # workbook = xlsxwriter.Workbook(file_name)
    # worksheet = workbook.add_worksheet()

    # # 写入现有数据
    # for row_num, row_data in enumerate(existing_data):
    #     for col_num, cell in enumerate(row_data):
    #         worksheet.write(row_num, col_num, cell)

    # # 写入新数据
    # row = len(existing_data)
    # for line in data:
    #     to_write = []
    #     for i in range(len(line)):
    #         value = line[i]
    #         if not first:  # 如果不是第一行，需要转换数据类型
    #             if types[i] == "int" or types[i] == "bigInt":
    #                 try:
    #                     value = int(value)
    #                 except ValueError:
    #                     value = 0
    #             elif types[i] == "double":
    #                 try:
    #                     value = float(value)
    #                 except ValueError:
    #                     value = 0.0
    #         if record[i]:
    #             to_write.append(value)
    #     first = False  # 更新 first 以跳过数据类型转换
    #     for col, item in enumerate(to_write):
    #         worksheet.write(row, col, item)
    #     row += 1

    # # 关闭工作簿
    # workbook.close()

    first = False
    if os.path.exists(file_name):
        # 加载现有的工作簿
        wb = load_workbook(file_name)
        # 行数读取
        num_rows = wb.active.max_row
        if num_rows > 1000:
            print("Excel文件中的数据行数已超过1000行，过多的行数将会导致追加模式写入数据速度变慢，建议增大任务保存对话框中的“每采集多少条数据保存一次”选项的值以提升采集速度，或者更换为CSV文件或MySQL数据库存储数据。正在读取数据，请稍等...")
            print("The number of rows in the Excel file already exceeds 1000, too many rows will cause the speed of writing data in append mode to slow down, it is recommended to increase the value of the 'Save every how many data' option in the task save dialog to improve the collection speed, or replace it with CSV file or MySQL database to store data. Reading data, please wait...")
        ws = wb.active
        if num_rows > 1000:
            print("读取数据完成，正在追加数据...")
            print("Reading data completed, appending data...")
    else:
        # 创建新的工作簿和工作表
        wb = Workbook()
        ws = wb.active
        first = True
    # 追加数据到工作表
    for line in data:
        if not first:  # 如果不是第一行，需要转换数据类型
            for i in range(len(line)):
                if types[i] == "int" or types[i] == "bigInt":
                    try:
                        line[i] = int(line[i])
                    except:
                        line[i] = 0
                elif types[i] == "double":
                    try:
                        line[i] = float(line[i])
                    except:
                        line[i] = 0.0
        else:
            first = False
        to_write = []
        for i in range(len(line)):
            if record[i]:
                to_write.append(line[i])
        try:
            ws.append(to_write)
        except:
            print("写入Excel文件失败，请检查数据类型是否正确。")
            print("Failed to write to Excel file, please check if the data type is correct.")
    # 保存工作簿
    try:
        wb.save(file_name)
    except:
        print("保存Excel文件失败，请检查文件是否被其他程序打开。")
        print("Failed to save Excel file, please check if the file is opened by other programs.")

class Time:
    def __init__(self, type1=""):
        self.t = int(round(time.time() * 1000))
        self.type = type1

    def end(self):
        at = int(round(time.time() * 1000))
        print("Time used for", self.type, ":", at - self.t, "ms")


def quote_mysql_column(name):
    # 字段名可能包含空格、括号或MySQL保留字，需要用反引号括起来|Field names may contain spaces, symbols or reserved words
    name = str(name).strip(" \t\r\n\v\f")  # MySQL不允许列名以空格结尾|MySQL rejects names ending in a space
    if re.fullmatch(r"`(?:[^`]|``)+`", name):  # 用户已手动添加反引号|already quoted by the user
        return name
    return "`" + name.replace("`", "``") + "`"


class myMySQL:
    def __init__(self, config_file="mysql_config.json"):
        # 读取配置文件
        try:
            if sys.platform == "darwin":
                if config_file.find("./") >= 0:
                    config_file = config_file.replace("./", "")
                config_file = os.path.expanduser(
                    "~/Library/Application Support/EasySpider/" + config_file)
            print("MySQL config file path: ", config_file)
            with open(config_file, 'r') as f:
                config = json.load(f)
                self.host = config["host"]
                self.port = config["port"]
                self.username = config["username"]
                self.password = config["password"]
                self.db = config["database"]
        except Exception as e:
            print("读取配置文件失败，请检查配置文件："+config_file+"是否存在，或配置信息是否有误。")
            print("Failed to read configuration file, please check if the configuration file: " +
                  config_file+" exists, or if the configuration information is incorrect.")
            print(e)
        self.connect()
        
    def connect(self):
        try:
            self.conn = pymysql.connect(
                host=self.host, port=self.port, user=self.username, passwd=self.password, db=self.db)
            print("成功连接到数据库。")
            print("Successfully connected to the database.")
        except:
            print("连接数据库失败，请检查配置文件是否正确。")
            print(
                "Failed to connect to the database, please check if the configuration file is correct.")
            sys.exit()

    def create_table(self, table_name, parameters, remove_if_exists=False):
        self.table_name = table_name
        self.field_sql = "("
        self.cursor = self.conn.cursor()
        # 检查表是否存在
        self.cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
        result = self.cursor.fetchone()
        # 如果表存在，删除它
        if result and remove_if_exists:
            self.cursor.execute(f"DROP TABLE {table_name}")
            result = None
            print(f'数据表 {table_name} 已存在，已删除。')

        sql = "CREATE TABLE " + table_name + \
            " (_id INT AUTO_INCREMENT PRIMARY KEY, "
        for item in parameters:
            try:
                recordASField = item["recordASField"]
            except:
                item["recordASField"] = True
            if item["recordASField"]:
                name = quote_mysql_column(item['name'])
                if item['type'] == 'int':
                    sql += f"{name} INT, "
                elif item['type'] == 'double':
                    sql += f"{name} DOUBLE, "
                elif item['type'] == 'text':
                    sql += f"{name} TEXT, "
                elif item['type'] == 'mediumText':
                    sql += f"{name} MEDIUMTEXT, "
                elif item['type'] == 'longText':
                    sql += f"{name} LONGTEXT, "
                elif item['type'] == 'datetime':
                    sql += f"{name} DATETIME, "
                elif item['type'] == 'date':
                    sql += f"{name} DATE, "
                elif item['type'] == 'time':
                    sql += f"{name} TIME, "
                elif item['type'] == 'varchar':
                    sql += f"{name} VARCHAR(255), "
                elif item['type'] == 'bigInt':
                    sql += f"{name} BIGINT, "
                self.field_sql += f"{name}, "
        # 移除最后的逗号并添加闭合的括号
        sql = sql.rstrip(', ') + ")"
        self.field_sql = self.field_sql.rstrip(', ') + ")"

        # 如果表不存在，创建它
        if not result:
            # 执行SQL命令
            self.cursor.execute(sql)
        else:
            print(f'数据表 {table_name} 已存在')
            print(f'The data table {table_name} already exists.')
        self.cursor.close()

    def write_to_mysql(self, OUTPUT, record, types):
        # 创建一个游标对象
        self.cursor = self.conn.cursor()

        for line in OUTPUT:
            for i in range(len(line)):
                if types[i] == "int" or types[i] == "bigInt":
                    try:
                        line[i] = int(line[i])
                    except Exception as e:
                        print(e)
                        line[i] = 0
                elif types[i] == "double":
                    try:
                        line[i] = float(line[i])
                    except Exception as e:
                        print(e)
                        line[i] = 0.0
                elif types[i] == "datetime":
                    try:
                        line[i] = datetime.datetime.strptime(
                            line[i], '%Y-%m-%d %H:%M:%S')
                    except Exception as e:
                        print(e)
                        line[i] = datetime.datetime.strptime(
                            "1970-01-01 00:00:00", '%Y-%m-%d %H:%M:%S')
                elif types[i] == "date":
                    try:
                        line[i] = datetime.datetime.strptime(
                            line[i], '%Y-%m-%d')
                    except Exception as e:
                        print(e)
                        line[i] = datetime.datetime.strptime(
                            "1970-01-01", '%Y-%m-%d')
                elif types[i] == "time":
                    try:
                        line[i] = datetime.datetime.strptime(
                            line[i], '%H:%M:%S')
                    except Exception as e:
                        print(e)
                        line[i] = datetime.datetime.strptime(
                            "00:00:00", '%H:%M:%S')
            to_write = []
            for i in range(len(line)):
                if record[i]:
                    to_write.append(line[i])
            # 构造插入数据的 SQL 语句, IGNORE表示如果主键重复则忽略
            # 传参时pymysql会对SQL做%格式化，因此列名中的%需要转义|escape % for PyMySQL's parameter formatting
            field_sql = self.field_sql.replace("%", "%%")
            sql = f'INSERT IGNORE INTO {self.table_name} {field_sql} VALUES ('
            for _ in to_write:
                sql += "%s, "
            # 移除最后的逗号并添加闭合的括号
            sql = sql.rstrip(', ') + ")"
            # 执行 SQL 语句
            try:
                self.cursor.execute(sql, to_write)
            except pymysql.OperationalError as e:
                print("Error:", e)
                print("Try to reconnect to the database...")
                self.connect()
                self.cursor = self.conn.cursor() # 重新创建游标对象
                self.cursor.execute(sql, to_write) # 重新执行SQL语句
                # self.write_to_mysql(OUTPUT, record, types)
            except Exception as e:
                print("Error:", e)
                print("Error SQL:", sql, to_write)
                print("插入数据库错误，请查看以上的错误提示，然后检查数据的类型是否正确，是否文本过长（超过一万的文本类型要设置为大文本）。")
                print("Inserting database error, please check the above error, and then check whether the data type is correct, whether the text is too long (text type over 10,000 should be set to large text).")
                print("重新执行任务时，请删除数据库中的数据表" + self.table_name + "，然后再次运行程序。")
                print("When re-executing the task, please delete the data table " +
                      self.table_name + " in the database, and then run the program again.")

        # 提交到数据库执行
        self.conn.commit()

        # 关闭游标和连接
        self.cursor.close()

    def remove_duplicate_data(self):
        self.cursor = self.conn.cursor()
        # 删除重复数据
        fields = self.field_sql[1:-1]  # 去掉最外层括号|drop the outer parentheses only
        sql = f"CREATE TABLE {self.table_name}_temp AS " + \
        f"SELECT MIN(_id) AS _id, " + fields + \
        f" FROM {self.table_name} GROUP BY " + fields + ";"
        self.cursor.execute(sql)
        sql = f"DELETE FROM {self.table_name};"
        self.cursor.execute(sql)
        sql = f"INSERT INTO {self.table_name} SELECT * FROM {self.table_name}_temp;"
        self.cursor.execute(sql)
        sql = f"DROP TABLE {self.table_name}_temp;"
        self.cursor.execute(sql)
        # 提交到数据库执行
        self.conn.commit()
        # 关闭游标和连接
        self.cursor.close()

    def close(self):
        try:
            self.conn.close()
            print("成功关闭数据库。")
            print("Successfully closed the database.")
        except:
            print("关闭数据库失败。")
            print("Failed to close the database.")
    
    def __del__(self):
        self.close()
