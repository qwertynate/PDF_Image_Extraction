# STEP 1
# import libraries
import fitz  # PyMuPDF
import io
from PIL import Image
import os

# Get user's PDF file directory
def get_valid_directory():
    while True:
        # global pdf_path
        pdf_path = input("Enter your pdf file directory:")
        pdf_path = pdf_path.strip().strip("'\"")
        if os.path.isdir(pdf_path):
            print(f"The directory exists and will be set to: {pdf_path}")
            return pdf_path
        else:
            print("The directory does not exist. Please enter a valid directory.")

# Search for pdf files
def list_pdf_files(directory):
    while True:
        os.chdir(directory)
        pdf_files = []
        count = 0
        for file in os.listdir(directory):
            if file.endswith('.pdf'):
                pdf_files.append(file)
                count += 1 

        print("Total PDF file(s):", count, "\n")
        if count == 0:
            print("No PDF files found in the directory. Please try again with a different directory.")
            directory = get_valid_directory()
        else:
            print("Here is the list of PDF files under the directory:")
            for file in pdf_files:
                print(file)
            return pdf_files

def process_file(file, pdf_path):
    try:
        pdf_full_path = os.path.join(pdf_path, file)
        try:
            pdf_file = fitz.open(pdf_full_path)
        except Exception as e:
            raise ValueError(f"Error reading PDF file: {file}: {e}")

        # ✅ Added: Track processed xrefs to avoid duplicate extractions
        processed_xrefs = set()

        # STEP 3
        # iterate over PDF pages
        for page_index in range(len(pdf_file)):

            # get the page itself
            page = pdf_file.load_page(page_index)  # load the page
            image_list = page.get_images(full=True)  # get images on the page

            # printing number of images found in this page
            if image_list:
                print(f"[+] Found a total of {len(image_list)} images on page {page_index}")
            else:
                print("[!] No images found on page", page_index)
            
            for image_index, img in enumerate(image_list, start=1):
                # get the XREF of the image
                # xrft: a cross-reference number, which is unique integer identifier for an object within a PDF file
                xref = img[0]  # Each object inside the PDF has an internal ID number, the xref.
                              # Like xref: 1350. this image is stored as object number 1350 in the PDF's internal table.
                print('xref', xref)

                # ✅ Skip duplicates
                if xref in processed_xrefs:
                    print(f"[-] Skipping duplicate image (xref {xref})")
                    continue
                processed_xrefs.add(xref)

                # extract the image bytes
                base_image = pdf_file.extract_image(xref)
                image_bytes = base_image["image"]

                # get the image extension
                image_ext = base_image["ext"]

                # Size filter (ignore tiny images)
                image_size_kb = len(image_bytes) / 1024
                if image_size_kb < 5:
                    print(f"[-] Skipped small image ({image_size_kb:.2f} KB)")
                    continue

                # ✅ NEW STEP: get visible bounding box of the image on the page
                bbox = page.get_image_bbox(img)

                # ✅ Render only the visible portion (cropped view)
                pix = page.get_pixmap(clip=bbox, dpi=300)

                # ✅ Optional: filter banner-like crops (very wide or tall)
                width, height = pix.width, pix.height
                # Skip invalid images with zero dimension
                if width == 0 or height == 0:
                    print(f"[-] Skipped image with invalid dimensions ({width}x{height})")
                    continue

                # Optional filter: remove very wide or tall banner-like crops
                aspect_ratio = width / height
                if aspect_ratio > 5 or aspect_ratio < 0.2:
                    print(f"[-] Skipped banner-like crop ({width}x{height}, aspect={aspect_ratio:.2f})")
                    continue

                # save the image
                # out_dir = pdf_path + "/extracted_images"
                out_dir = os.path.join(pdf_path, "extracted_images")
                os.makedirs(out_dir, exist_ok=True)

                # ✅ Save cropped image (PNG format for consistency)
                image_name = os.path.join(out_dir, f"{file}_page{page_index+1}_img{image_index}_cropped.png")
                pix.save(image_name)
                print(f"[+] Cropped image saved as {image_name}")

                # Parallel computing
                # remove the image if they already exist

        pdf_file.close()
    except Exception as e:
        print(f"An error occurred while processing {file}: {e}")
        import traceback
        traceback.print_exc()
        raise

# Main execution flow
def main():
    pdf_path = get_valid_directory()
    pdf_files = list_pdf_files(pdf_path)
    for f in pdf_files:
        print(f"\nProcessing: {f}")
        process_file(f, pdf_path)
    print("\n All done")

if __name__ == "__main__":
    main()
