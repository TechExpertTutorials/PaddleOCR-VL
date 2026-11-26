from paddleocr import PaddleOCRVL

documents = [
    "dl1.jpg",
    "sample.jpg"  # replace with your second document path
]

pipeline = PaddleOCRVL(
    pipeline_version="v1.6",
    use_seal_recognition=True,
    use_ocr_for_image_block=True
)

for doc_path in documents:
    print(f"\n--- Processing: {doc_path} ---")
    output = pipeline.predict(doc_path)

    for res in output:
        res.print()
        res.save_to_json(save_path="output")
        res.save_to_markdown(save_path="output")

# TODO: Add a flag_for_human_review() helper to mark blocks with possible errors,
# misspellings, or non-dictionary words (such as "fample") with "needs_review": True
# in the output JSON and highlight them for manual verification.

# TODO: Save any images found to a separate image file for additional processing (see imgs dir)
