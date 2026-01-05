import os
import fitz
from operator import itemgetter

def getPagesText(doc: fitz.Document) -> list[str]:
    '''get text of all pages in a document'''
    pages_text = []
    for page in doc:
        page_text = page.get_text()
        pages_text.append(page_text)
    return pages_text

def getBlocks(doc: fitz.Document) -> list[tuple]:
    '''get blocks of a document'''
    doc_blocks_list = []
    filtered_doc_blocks_list = []
    for page in doc:
        output = page.get_text("blocks")
        pre_block_id = 0
        # output = (x0, y0, x1, y1, "lines in the block", block_id, block_type)
        for block in output:
            if block[6] == 0:                   # if block type is text (not img)
                #if pre_block_id != block[5]:    # if previous block is another block than the current
                #lines = block[4]
                doc_blocks_list.append(block)
    # filter out References and the pages after that
    # MAYBE THERE IS A BETTER WAY TO DO THIS LATER!!!
    for block in doc_blocks_list:
        if (block[4] == "References") or (block[4] == "References\n") or (block[4] == "REFERENCES") or (block[4] == "REFERENCES\n"):
            break;
        else:
            filtered_doc_blocks_list.append(block)
    #print("filtered doc blocks list: ", filtered_doc_blocks_list)
    return filtered_doc_blocks_list

def getFontSizes(doc: fitz.Document) -> tuple[list, list]:
    '''get font sizes of a document'''
    styles = {}
    font_counts: dict = {}
    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if block["type"] == 0:
                for line in block["lines"]:
                    for span in line["spans"]:
                        identifier = "{0}".format(span['size'])
                        styles[identifier] = {'size': span['size'], 'font': span['font']}
                        font_counts[identifier] = font_counts.get(identifier, 0) + 1    # count fonts usage
    font_counts_csorted = sorted(font_counts.items(), key = itemgetter(1), reverse = True)
    list_font_counts = []
    for item in font_counts_csorted:
        itemlist = list(item)
        string = itemlist[0]
        integer = float(string)
        itemlist[0] = integer
        list_font_counts.append(itemlist)
    font_counts_fsorted = sorted(list_font_counts, key = itemgetter(0))
    return font_counts_csorted, font_counts_fsorted

def getTitleAuthors(doc: fitz.Document) -> tuple[str, str]:
    '''get title (take first 10 blocks and look for max font) AND get authors (take first 10 blocks and look for second max)'''
    maxFontSize = 0
    maxFontSizeWords = []
    firstPage = doc[0] 
    blocks = firstPage.get_text("dict")["blocks"]
    for block in blocks[:10]:
        if block["type"] == 0:
            for line in block["lines"]:
                for span in line["spans"]:
                    if len(span['text']) > 1:
                        maxFontSizeWords.append((span['size'], span['text'], block['number']))
    sortedMaxWords = sorted(maxFontSizeWords, key=lambda span: -span[0])
    #print("sorted max words: ", sortedMaxWords)
    maxWords = sortedMaxWords[0]
    #print("maxWords: ", maxWords)
    for word in sortedMaxWords:
        if word[0] < maxWords[0]:
            secondMaxWords = word
            break;
    #print("secondMaxWords: ", secondMaxWords)
    titleBlock = []
    for sortedMaxWord in sortedMaxWords[::-1]:
        if maxWords[0] == sortedMaxWord[0]:
            titleBlock.append(sortedMaxWord)
    authorsBlock: list = []
    for sortedMaxWord in sortedMaxWords[::-1]:
        if secondMaxWords[0] == sortedMaxWord[0]:
            if authorsBlock and (authorsBlock[-1] != ","):
                authorsBlock.append((0, ",", 0))
            authorsBlock.append(sortedMaxWord)
    # get title text
    title = ""
    for span in titleBlock:
        title = '{} {}'.format(span[1], title)
    #print("title: ", title)
    # get authors text
    authors = ""
    for span in authorsBlock:
        authors = '{} {}'.format(span[1], authors)
    if authors[-1] == "," or authors[-1] == " ":
        authors = authors[:-1]
    #print("authors: ", authors)
    return title, authors

def getAbstract(blocks_list: list[tuple]) -> str:
    '''get abstract from blocks'''
    text = ''
    for block in blocks_list:
        if ("Abstract" in block[4]) or ("Abstract\n" in block[4]) or ("ABSTRACT" in block[4]) or ("ABSTRACT\n" in block[4]): # has to be upper case (and the first word in the block) 
            text = block[4]
    abstract = text.replace("\n", "")
    return abstract

def getPageImages(doc: fitz.Document, stem: str) -> None:
    '''get images from a document'''
    os.makedirs("extracted_pages", exist_ok=True)
    for page in doc:
        pix = page.get_pixmap(dpi = 500)
        pix.save("extracted_pages/%s-page-%i.png" % (stem, page.number+1))
