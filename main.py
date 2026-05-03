import os
import json
import tarfile
import glob
import ctypes
import tkinter as tk
from tkinter import filedialog
from envs import DESTINATION_DIR


def get_target_directory():
    """開啟視窗讓使用者選擇要處理的根資料夾"""
    root = tk.Tk()
    root.withdraw()  # 隱藏主視窗
    folder_path = filedialog.askdirectory(title="請選擇包含多批資料的資料夾")
    return folder_path


def hide_file_on_windows(filepath):
    """在 Windows 系統中將檔案設為隱藏屬性"""
    FILE_ATTRIBUTE_HIDDEN = 0x02
    ret = ctypes.windll.kernel32.SetFileAttributesW(filepath, FILE_ATTRIBUTE_HIDDEN)
    if not ret:
        print(f"警告：無法將 {filepath} 設為隱藏。")


def main():
    base_dir = get_target_directory()
    if not base_dir:
        print("未選擇資料夾，程式結束。")
        return

    # 確保目的地資料夾存在
    if not os.path.exists(DESTINATION_DIR):
        print(f"{DESTINATION_DIR} 不存在，請選設定正確的 DESTINATION_DIR")
        return

    # 遍歷選擇的資料夾底下的所有項目
    for folder_name in os.listdir(base_dir):
        folder_path = os.path.join(base_dir, folder_name)

        # 確保它是一個資料夾
        if not os.path.isdir(folder_path):
            continue

        # 1. 檢查是否有 .uploaded 隱藏檔案
        uploaded_marker = os.path.join(folder_path, ".uploaded")
        if os.path.exists(uploaded_marker):
            print(f"[{folder_name}] 發現 .uploaded 檔案，已略過此資料夾。")
            continue

        # 2. 檢查是否有 JSON 檔案並讀取內容
        # 假設每個資料夾內只有一個主要的 json 檔案，抓取第一個符合的
        json_files = glob.glob(os.path.join(folder_path, "*.json"))
        if not json_files:
            print(f"[{folder_name}] 找不到 JSON 檔案，已略過。")
            continue

        target_json_path = json_files[0]
        try:
            with open(target_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[{folder_name}] 讀取或解析 JSON 失敗 ({e})，已略過。")
            continue

        # 取得 id 與 swapped_date
        folder_id = data.get("id")
        swapped_date = data.get("swapped_date")

        if not folder_id or not swapped_date:
            print(
                f"[{folder_name}] JSON 內容缺少 id 或 swapped_date，無法命名 tar 檔，已略過。"
            )
            continue

        # 3. 打包成 tar 檔
        tar_filename = f"{folder_id}_{swapped_date}.tar"
        tar_path = os.path.join(DESTINATION_DIR, tar_filename)

        print(f"[{folder_name}] 正在打包為 {tar_filename} ...")
        try:
            # 建立 tar 檔案
            with tarfile.open(tar_path, "w") as tar:
                # arcname 參數可以確保打包出來的 tar 裡面直接是資料夾結構，而不會帶有絕對路徑
                tar.add(folder_path, arcname=folder_name)

            # 4. 在原資料夾建立 .uploaded 檔案，並在 Windows 中設為隱藏
            with open(uploaded_marker, "w", encoding="utf-8") as f:
                f.write("Packed and ready for upload.")

            hide_file_on_windows(uploaded_marker)
            print(f"[{folder_name}] 處理完成。\n")

        except Exception as e:
            print(f"[{folder_name}] 處理過程中發生錯誤: {e}\n")


if __name__ == "__main__":
    main()
