from llama_parse import LlamaParse
import os

# Initialize the LlamaParse parser
# SECURITY: API key must be set via LLAMA_CLOUD_API_KEY environment variable
# Set it in your shell: export LLAMA_CLOUD_API_KEY=your-api-key-here
# Or create a .env file (see .env.example in project root)
llama_api_key = os.environ.get("LLAMA_CLOUD_API_KEY")
if not llama_api_key:
    raise ValueError(
        "LLAMA_CLOUD_API_KEY environment variable not set. "
        "Get your key from https://cloud.llamaindex.ai/ and set: "
        "export LLAMA_CLOUD_API_KEY=your-key"
    )

parser = LlamaParse(
    api_key=llama_api_key,
    result_type="markdown",
    verbose=True,
    parsing_instruction="Extract the text from the PDF and format it as Markdown, preserving headings, lists, code blocks, images and non-text elements.",
    is_formatting_instruction=False,
)

# # Define parsing instructions for a document
# parsing_instruction = """
# Extract the text from the PDF and format it as Markdown, preserving headings, lists, code blocks, images and non-text elements.
# """

# Parse the document
parsed_documents = parser.load_data("data/academic_paper.pdf")

# Save the parsed results
with open("output/llama_parse/academic.md", "w") as f:
    for doc in parsed_documents:
        f.write(doc.text + "\n")
