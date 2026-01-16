import os
import pandas as pd

def convert_csv_folder_to_xlsx(folder_path, output_subfolder=None):
    """
    Converts all CSV files in a folder to XLSX format using pandas.

    Args:
        folder_path (str): Path to the folder containing .csv files.
        output_subfolder (str, optional): Name of a subfolder where .xlsx files will be saved.
                                          If None, saves next to original CSVs.
    """
    if output_subfolder:
        output_dir = os.path.join(folder_path, output_subfolder)
        os.makedirs(output_dir, exist_ok=True)
    else:
        output_dir = folder_path

    csv_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.csv')]

    if not csv_files:
        print("⚠️ No CSV files found in this folder.")
        return

    for filename in csv_files:
        csv_path = os.path.join(folder_path, filename)
        xlsx_filename = filename.rsplit('.', 1)[0] + '.xlsx'
        xlsx_path = os.path.join(output_dir, xlsx_filename)

        try:
            print(f"🔄 Converting: {filename}")
            df = pd.read_csv(csv_path, dtype=str, encoding='utf-8', engine='python')
            df.to_excel(xlsx_path, index=False, engine='openpyxl')
            print(f"✅ Saved: {xlsx_path}")
        except Exception as e:
            print(f"❌ Error converting {filename}: {e}")

    print("\n🎉 Conversion complete!")


if __name__ == "__main__":
    # Ask user for folder path
    folder = input("📂 Enter the full path to the folder containing CSV files: ").strip()

    if not os.path.exists(folder):
        print("❌ The specified folder does not exist. Please check the path and try again.")
    else:
        # Ask user if they want to save XLSX files in a subfolder
        choice = input("💾 Do you want to save converted files in a subfolder? (y/n): ").strip().lower()

        if choice == 'y':
            subfolder = input("🗂️ Enter subfolder name (e.g., converted_xlsx): ").strip()
            convert_csv_folder_to_xlsx(folder, output_subfolder=subfolder)
        else:
            convert_csv_folder_to_xlsx(folder, output_subfolder=None)