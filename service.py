import fitz
import nltk
import os
import time
import panel as pn
from pathlib import Path

from src.data import (
    getPagesText,
    getBlocks,
    getTitleAuthors,
    getAbstract,
    getPageImages,
)

from src.analysis import (
    sentenceSplitting,
    partOfSpeechTagging,
    nounPhraseChunking,
    lemmatizing,
    eliminateStopwords,
    getSpecialWords,
    buildVectors,
    doubleOccurence,
    calcDerivation,
    extractImages,
    resizeImages,
    classifyImages,
)

from src.layout import (
    selectImages,
    getImagePositions,
    getDocCardWidthHeight,
    getFreeSpaceRect,
    sortRectangles,
    getTooltipsPageNumbs,
    find_top_k_terms_docCard,
    countTermAmount,
    getTermColors,
    getBackgroundColor,
    find_top_k_terms,
)

from src.cache import (
    DocumentAnalysisCache,
    DocCardCache,
    pdf_hash,
)

from src.render import (
    posTerms,
    makeImgButtons,
    createDocCard,
)

def analyzeDocument(doc: fitz.Document, stem: str) -> DocumentAnalysisCache:
    '''analyze document and return intermediate results'''
    pages_text = getPagesText(doc)
    maxKeyterms = 9
    blocks_list = getBlocks(doc)
    #font_sizes_csorted, font_sizes_fsorted = getFontSizes(doc)
    title, authors = getTitleAuthors(doc)
    abstract = getAbstract(blocks_list)
    getPageImages(doc, stem)
    blocks_sen_list = sentenceSplitting(blocks_list)
    blocks_words_pos_list = partOfSpeechTagging(blocks_sen_list)
    blocks_chunked_sen_list, blocks_chunked_grammar_list, blocks_chunked_words_list = nounPhraseChunking(blocks_words_pos_list)
    blocks_lemma_words_list = lemmatizing(blocks_chunked_words_list)
    # eliminate stopwords, if there are some left after preprocessing
    # noise like punctuation and verbs are already removed in the previous Preprocessing
    blocks_filtered_words = eliminateStopwords(blocks_lemma_words_list)
    # build every rightmost sub phrases (generalizations) of compound nouns and also consider them
    words = getSpecialWords(blocks_filtered_words)
    # build vector for each term, e.g. "term" = [0,1,0,0,2,0] (# occurrences of "term" in every block)
    terms_list_filtered, terms_vector_filtered, terms_summed_filtered = buildVectors(words)
    # boost compund nouns by doubling their occurence counts
    terms_vector_filtered, terms_summed_filtered = doubleOccurence(
        terms_list_filtered,
        terms_vector_filtered,
        terms_summed_filtered
    )
    terms_scores_norm, terms_and_scores = calcDerivation(
        words,
        terms_vector_filtered,
        terms_summed_filtered,
        terms_list_filtered
    )
    # top-k terms with highest score are extracted
    # called now for max and again when k is defined
    top_k_terms, top_k_terms_scores = find_top_k_terms(maxKeyterms, terms_and_scores)
    blocks_data = extractImages(doc, stem)
    # important = key term found in caption
    # resize image according to its importance
    resized_data = resizeImages(blocks_data, top_k_terms_scores, stem)
    img_classes = classifyImages(blocks_data, resized_data, stem)
    # 1. 1 img from each class
    # if one class not represented -> discard last img and take largest img of missing class
    # 2. area of all imgs should be larger than 25% of largest img,
    # if not -> discard
    filtered_imgs = selectImages(img_classes)
    # with img packing tool
    img_positions, img_positions_extended = getImagePositions(filtered_imgs)
    # when positioning the images, calculate the free space, where the keywords are inserted
    max_x_doccard, max_y_doccard = getDocCardWidthHeight(img_positions_extended)
    free_space_rectangles = getFreeSpaceRect(
        img_positions_extended,
        max_x_doccard,
        max_y_doccard
    )
    sorted_rectangles = sortRectangles(free_space_rectangles)
    return DocumentAnalysisCache(
        pages_text=pages_text,
        maxKeyterms=maxKeyterms,
        blocks_list=blocks_list,
        title=title,
        authors=authors,
        abstract=abstract,
        terms_and_scores=terms_and_scores,
        top_k_terms_scores=top_k_terms_scores,
        blocks_data=blocks_data,
        resized_data=resized_data,
        filtered_imgs=filtered_imgs,
        img_positions=img_positions,
        img_positions_extended=img_positions_extended,
        max_x_doccard=max_x_doccard,
        max_y_doccard=max_y_doccard,
        free_space_rectangles=free_space_rectangles,
        sorted_rectangles=sorted_rectangles
    )

def buildDocumentCard(doc: fitz.Document, stem: str, analysis: DocumentAnalysisCache) -> pn.Column:
    '''build document card from analyzed data'''
    # create the overview pane
    #overview = makeOverview(max_x_doccard, max_y_doccard, filtered_imgs, free_space_rectangles, background_col, img_positions)
    # get tooltips and page number for the images
    img_pages, tooltips, abstact_tooltip = getTooltipsPageNumbs(
        analysis.filtered_imgs,
        analysis.resized_data,
        analysis.abstract
    )
    img_buttons, img_panes = makeImgButtons(
        analysis.filtered_imgs,
        tooltips,
        analysis.img_positions,
        stem
    )
    top_k_terms_docCard, top_k_terms_scores_docCard = find_top_k_terms_docCard(
        analysis.maxKeyterms,
        analysis.max_x_doccard,
        analysis.max_y_doccard,
        analysis.filtered_imgs,
        analysis.terms_and_scores
    )
    term_sizes_positions, term_panes, str_buttons = posTerms(
        top_k_terms_scores_docCard,
        analysis.sorted_rectangles
    )
    if term_sizes_positions:
        terms_amount_norm, terms_amount, min_amount, max_amount = countTermAmount(
            analysis.pages_text,
            term_sizes_positions
        )
        terms_colors = getTermColors(
            terms_amount_norm,
            terms_amount,
            min_amount,
            max_amount
        )
    else:
        terms_colors = [(0, 0, 0)]
    # get most frequent H value in HSV images for background except grey colors
    if analysis.filtered_imgs:
        background_col, background_col_str = getBackgroundColor(
            analysis.filtered_imgs,
            stem
        )
    else:
        background_col = [240, 240, 240]
        background_col_str = "rgb(240,240,240)"
    docCard = createDocCard(
        doc,
        analysis.authors,
        analysis.title,
        background_col,
        background_col_str,
        abstact_tooltip,
        analysis.max_x_doccard,
        analysis.max_y_doccard,
        analysis.free_space_rectangles,
        img_buttons,
        img_panes,
        term_panes,
        str_buttons,
        terms_colors,
        img_pages,
        stem
    )
    return docCard

if __name__ == "__main__":
    # ensure that the necessary NLTK data packages are downloaded
    try:
        nltk.data.find('taggers/averaged_perceptron_tagger_eng')
    except LookupError:
        nltk.download('averaged_perceptron_tagger_eng')
    pdf_path = Path("input/").glob("*.pdf")
    pdf_files = [str(file.absolute()) for file in pdf_path]
    print("input files:", pdf_files)
    doccards = []
    total_start = time.perf_counter()
    for i, path in enumerate(pdf_files):
        file_start = time.perf_counter()
        base = os.path.basename(path)
        stem = os.path.splitext(base)[0]
        # compute hash (can be shortened if you want)
        key = pdf_hash(path)
        # key = pdf_hash(path)[:16]
        print(f"\n[{i+1}/{len(pdf_files)}] processing:", stem)
        analysis_start = time.perf_counter()
        analysis = DocCardCache.load(key)
        if analysis is not None:
            print("  → cache HIT")
            doc = fitz.open(path)
            docCard = buildDocumentCard(doc, stem, analysis)
            cache_status = "HIT"
        else:
            print("  → cache MISS, computing analysis...")
            doc = fitz.open(path)
            analysis = analyzeDocument(doc, stem)
            DocCardCache.save(key, analysis)
            print("  → cached")
            docCard = buildDocumentCard(doc, stem, analysis)
            cache_status = "MISS"
        analysis_end = time.perf_counter()
        doccards.append(docCard)
        file_end = time.perf_counter()
        print(
            f"  → cache: {cache_status}, "
            f"analysis+build: {analysis_end - analysis_start:.3f}s, "
            f"total file: {file_end - file_start:.3f}s"
        )
    total_end = time.perf_counter()
    print("\n===================================")
    print(f"Total processing time: {total_end - total_start:.3f}s")
    print("===================================")
    box = pn.FlexBox(
        *doccards,
        justify_content="center",
        align_items="flex-start",
        sizing_mode="stretch_width"
    )
    box.show()
