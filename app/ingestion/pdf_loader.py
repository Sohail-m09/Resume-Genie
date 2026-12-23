from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from pypdf import PdfReader

from guards.limits import check_page_count


def load_pdf(file_path : str) -> list[Document]:
    # Count the pages first, so a huge PDF is refused before reading it.
    check_page_count(len(PdfReader(file_path).pages))

    loader = PyPDFLoader(file_path)
    return loader.load()

''' 
Loads a pdf file and return it's pages ad langchain documents 
Returns a list of Document objects, usually one per page
'''