import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.stem import WordNetLemmatizer
import numpy as np
from PIL import Image
import fitz
import string
import os

def sentenceSplitting(blocks_list: list[tuple]) -> list[list[str]]:
    """Split the sentences in the blocks"""
    blocks_sen_list = []
    for block in blocks_list:
        block_string = block[4]
        block_sen = sent_tokenize(block_string)
        blocks_sen_list.append(block_sen)
    return blocks_sen_list # every element in this list is a block, which contains its splitted sentences

def partOfSpeechTagging(blocks_sen_list: list[list[str]]) -> list[list[list[tuple]]]:
    """Tag the words in the sentences with their part of speech"""
    blocks_words_list = []
    blocks_words_pos_list = []
    for block in blocks_sen_list:
        words_list = []
        words_pos_list = []
        for sentence in block:
            words_in_sentence = word_tokenize(sentence)
            words_pos_tags = nltk.pos_tag(words_in_sentence)
            words_list.append(words_in_sentence)
            words_pos_list.append(words_pos_tags)
        blocks_words_list.append(words_list)
        blocks_words_pos_list.append(words_pos_list)
    return blocks_words_pos_list

def nounPhraseChunking(blocks_words_pos_list: list[list[list[tuple]]]) -> tuple[list[list[nltk.Tree]], list[list[nltk.Tree]], list[list[list[str]]]]:
    """Chunk the words in the sentences with their part of speech(for more imformation please see the function body)"""
    # The grammar can still be extended or adapted
    # At the moment, noun phrases that appear at the beginning of a sentence
    # followed by other nouns are not chunked yet
    # because they are tagged as NNP even though they should be NN
    grammar = """
        NP: {<VBG>*<JJ>*<NN>+<NNS>*<NNP>*}
            {<VBG>*<JJ>*<NNS>+<NN>*<NNP>*}
            {<VBG>*<JJ>*<NNP>+<NN>*<NNS>*}
    """
    chunk_parser = nltk.RegexpParser(grammar)
    blocks_chunked_sen_list = []
    blocks_chunked_grammar_list = []
    for block in blocks_words_pos_list:
        chunked_sen_list = []
        chunked_grammar_list = []
        for sentence in block:
            chunked_sen_tree = chunk_parser.parse(sentence)
            chunked_sen_list.append(chunked_sen_tree)
            # find the subtrees with the correct grammar we are searching for
            # eliminate noise like punctuation and verbs
            for subtree in chunked_sen_tree.subtrees():
                if subtree.label() == 'NP': 
                    chunked_grammar_list.append(subtree)
        blocks_chunked_sen_list.append(chunked_sen_list)
        blocks_chunked_grammar_list.append(chunked_grammar_list)
    # filter out the words without its tag per sentence and block
    blocks_chunked_words_list = []
    for block in blocks_chunked_grammar_list:
        sen_words_list = []
        for sen_tree in block:
            words_list = []
            for word in sen_tree:
                # Additionally, some punctuation marks are interpreted as adjectives
                # so they need to be filtered out separately
                words_list.append(word[0])
            sen_words_list.append(words_list)
        blocks_chunked_words_list.append(sen_words_list)
    return blocks_chunked_sen_list, blocks_chunked_grammar_list, blocks_chunked_words_list

def lemmatizing(blocks_chunked_words_list: list[list[list[str]]]) -> list[list[list[str]]]:
    """Lemmatize the words in the sentences"""
    lemmatizer = WordNetLemmatizer()
    blocks_lemma_words_list = []
    for block in blocks_chunked_words_list:
        lemma_sen_list = []
        for sentence in block:
            lemma_words_list = []
            for word in sentence:
                lemma_word = lemmatizer.lemmatize(word)
                lemma_words_list.append(lemma_word)
            lemma_sen_list.append(lemma_words_list)
        blocks_lemma_words_list.append(lemma_sen_list)
    return blocks_lemma_words_list

def eliminateStopwords(blocks_lemma_words_list: list[list[list[str]]]) -> list[list[list[str]]]:
    """Eliminate the stopwords from the lemmatized words in the sentences"""
    stopwords = nltk.corpus.stopwords.words('english')
    extendStopwordsList = ['et', 'al', 'pp', 'e.g.', 'fig.', 'fig']
    stopwords.extend(extendStopwordsList)
    punctuations = string.punctuation + "“”’•"
    punct_without_hyphen = punctuations.replace("-", "")
    #print("Punctuations: ", punct_without_hyphen)
    blocks_filtered_words = []
    for block in blocks_lemma_words_list:
        sen_filtered_words = []
        for sentence in block:
            sentence_filtered = [word for word in sentence if len(word) >= 2]
            filtered_words = []
            for word in sentence_filtered:
                usable = True
                for punct in punct_without_hyphen:
                    if punct in word:
                        usable = False
                if (word not in punct_without_hyphen) and usable:
                    lowercaseWord = word.casefold()         # casefold to ignore upper case letters
                    if (lowercaseWord not in stopwords):
                        if word:    # be sure that all arrays are not empty, otherwise there can be empty arrays in filtered words
                            filtered_words.append(word)
            if filtered_words:
                sen_filtered_words.append(filtered_words)
        if sen_filtered_words:
            blocks_filtered_words.append(sen_filtered_words)
    #print("blocks_filtered_words: ", blocks_filtered_words)
    return blocks_filtered_words

def getSpecialWords(blocks_filtered_words: list[list[list[str]]]) -> list[list[list[str]]]:
    """Get the special words from the filtered words"""
    blocks_special_words = []
    for block in blocks_filtered_words:
        sen_special = []
        for sentence in block:
            length = len(sentence)
            sen_special.append(sentence)
            new_sen = sentence.copy()
            for i in range(length-1):
                new_sen = new_sen.copy()
                new_sen.pop(0)
                sen_special.append(new_sen)
        blocks_special_words.append(sen_special)
    return blocks_special_words

def buildVectors(words: list[list[list[str]]]) -> tuple[list[list[str]], list[list[int]], list[int]]:
    """Build vectors for the words in the sentences"""
    # all terms in the doc in one list
    terms_list = []
    for block in words:
        for term in block:
            if term not in terms_list:
                terms_list.append(term)
    # build empty vectors for each term in the list
    terms_vector = []
    for term in terms_list:
        term_vector = [0]*len(words) # for every term, there is now a vector with the length of #blocks
        terms_vector.append(term_vector)
    # fill vectors
    term_id = 0
    for term in terms_list:
        block_id = 0
        for block in words:
            counter = block.count(term)          # count occurences of term in block
            #print(term, counter)
            terms_vector[term_id][block_id] = counter
            block_id += 1         
        term_id += 1
    # sum up occurrences for all terms in whole doc
    terms_summed = []
    for term in terms_vector:
        sum = 0
        for occurence in term:
            sum += occurence
        terms_summed.append(sum)
    # only keep terms that occur at least 7 times
    terms_list_filtered = []
    terms_vector_filtered = []
    terms_summed_filtered = []
    index = 0
    for term_sum in terms_summed:
        if term_sum >= 7:
            terms_list_filtered.append(terms_list[index])
            terms_vector_filtered.append(terms_vector[index])
            terms_summed_filtered.append(terms_summed[index])
        index += 1
    #print("terms list filtered: ", terms_list_filtered)
    #print("terms summed filtered: ", terms_summed_filtered)
    return terms_list_filtered, terms_vector_filtered, terms_summed_filtered

def doubleOccurence(terms_list_filtered: list[list[str]], terms_vector_filtered: list[list[int]], terms_summed_filtered: list[int]) -> tuple[list[list[int]], list[int]]:
    """Double the occurrences of terms that have a length of 2 or more"""
    index = 0
    for term in terms_list_filtered:
        if len(term)>=2:
            terms_vector_filtered[index] = terms_vector_filtered[index]*2
            terms_summed_filtered[index] = terms_summed_filtered[index]*2
        index += 1
    return terms_vector_filtered, terms_summed_filtered

def calcDerivation(words: list[list[list[str]]], terms_vector_filtered: list[list[int]], terms_summed_filtered: list[int], terms_list_filtered: list[list[str]]) -> tuple[list[float], list[tuple[list[str], float]]]:
    """Calculate the derivation of the terms"""
    size_D = 0
    for block in words:
        size_D += len(block)
    terms_scores = []
    term_id = 0
    for term_vector in terms_vector_filtered:
        chi = 0
        block_id = 0
        for block in words:
            freq_t_s = term_vector[block_id]
            if freq_t_s > 0:
                freq_t_D = terms_summed_filtered[term_id]
                size_s = len(block)
                exp_freq = freq_t_D * (size_s/size_D)
                subtraction = freq_t_s - exp_freq
                upper_term = pow(subtraction, 2)
                sum = upper_term/freq_t_s
            else: sum = 0
            chi += sum
            block_id += 1
        terms_scores.append(chi)
        term_id += 1
    # normalize between 0 and 1
    terms_scores_norm = []
    min_score = min(terms_scores)
    max_score = max(terms_scores)
    for score in terms_scores:
        score_norm = (score - min_score) / (max_score - min_score)
        terms_scores_norm.append(score_norm)
    # concatenate terms with their score
    zipped_terms_and_scores = zip(terms_list_filtered, terms_scores_norm)
    terms_and_scores = list(zipped_terms_and_scores)
    return terms_scores_norm, terms_and_scores

def extractImages(doc: fitz.Document, stem: str) -> list[tuple]:
    """Extract images from the document"""
    workdir = 'extracted_images'
    os.makedirs(workdir, exist_ok=True)
    blocks_data = []
    pixmaps = []
    imgnr = 1
    for page in doc:
        d = page.get_text("dict")
        blocks = d["blocks"]
        splitted_img_bboxes =[]
        block_number = 0
        img_found = False
        for block in blocks:
            block_number += 1
            if block["type"] == 1:         # img
                splitted_img_bboxes.append(block['bbox'])
                img_found = True
            elif block["type"] == 0:       # txt
                if (img_found == True):    # there was an img before, so the block is a description
                    # 1. check if description starts with "Fig" or "Tab"
                    lines = block["lines"]
                    first_line = lines[0]
                    spans = first_line["spans"]
                    first_span = spans[0]
                    text = first_span["text"]
                    words = word_tokenize(text)
                    first_word = words[0]
                    if(first_word == "Fig") or (first_word == "Tab"):
                        line_description = []
                        for line in lines:
                            span_description = []
                            spans = line["spans"]
                            for span in spans:
                                #if previous_block["type"] == 1:  # description should be directly under the Fig, but sometimes there are words in the Fig, on the bottom
                                    span_description.append(span["text"])
                            line_description.append(span_description)
                        #block_descriptions.append((imgnr, line_description))
                        #print(block_description)
                        # 2. get the img pixmap with the cropped bbox of all splitted img bboxes
                        if len(splitted_img_bboxes) > 0:
                            min_x0 = min(splitted_img_bboxes, key = lambda x:x[0])
                            min_y0 = min(splitted_img_bboxes, key = lambda x:x[1])
                            max_x1 = max(splitted_img_bboxes, key = lambda x:x[2])
                            max_y1 = max(splitted_img_bboxes, key = lambda x:x[3])
                            page.set_cropbox(fitz.Rect(min_x0[0], min_y0[1], max_x1[2], max_y1[3]))
                            pix = page.get_pixmap(dpi = 500)
                            #print(pix)
                            pixmaps.append(pix)
                            pix.save(os.path.join(workdir, stem + "-img-%i.png" % (imgnr)))
                            blocks_data.append((imgnr, pix.width, pix.height, line_description, page.number +1))
                            imgnr += 1
                            img_found = False
                            splitted_img_bboxes =[]
                    else: splitted_img_bboxes.append(block['bbox'])
    #print(blocks_data)
    #print(len(blocks_data)) # image count
    #for i in range(1, len(blocks_data)+1):
        #print(i)
        #image = Image.open(os.path.join(workdir,'img-%i.png' % i))
        #image.show()
    return blocks_data

def resizeImages(blocks_data: list[tuple], top_k_terms_scores: list[tuple], stem: str) -> list[list]:
    """Resize images based on the top k terms"""
    workdir = 'extracted_images'
    scale_max = 0.5    # controls influence of key terms
    resized_data = []
    for block_data in blocks_data:
        found_terms = []
        text = block_data[3]
        for line in text:
            for span in line:
                words = word_tokenize(span)
                for word in words:
                    for term in top_k_terms_scores:
                        if word in term[0]:
                            found_terms.append(term)
        if found_terms:
            w_max = max(found_terms, key = lambda x:x[1])
            scale = scale_max * w_max[1]
        else:
            scale = 0
        aslist = list(block_data)
        aslist[1] *= scale
        aslist[2] *= scale
        resized_data.append(aslist)
    # resize the saved images
    for data in resized_data:
        image = Image.open(os.path.join(workdir, stem + '-img-%i.png' % data[0]))
        if (data[1] != 0) and (data[2] != 0):
            resized_image = image.resize((int(data[1]), int(data[2])))
            resized_image.save(os.path.join(workdir, stem + '-resized_img-%i.png' % data[0]))
        #scale = 0.5
        #size = (int(scale * image.size[0]), int(scale * image.size[1]))
        #scaled_img = image.resize(size)
        #scaled_img.save(os.path.join(workdir, stem + '-resized_img-%i.png' % data[0]))
    return resized_data

def classifyImages(blocks_data: list[tuple], resized_data: list[list], stem: str) -> list[tuple]:
    """Classify images as A or B"""
    workdir = 'extracted_images'
    img_classes = []
    for i in range(1, len(resized_data)+1):
    #print(i)
        try:
            image = Image.open(os.path.join(workdir, stem + '-resized_img-%i.png' % i))
            pixels = image.load() 
            width, height = image.size
            img_size = width * height
            all_pixels = []
            white_count = 0
            for x in range(width):
                for y in range(height):
                    cpixel = pixels[x, y]
                    #print(cpixel)
                    luma = (0.3 * cpixel[0]) + (0.59 * cpixel[1]) + (0.11 * cpixel[2])
                    all_pixels.append(luma)
                    if cpixel == (255, 255, 255):
                        white_count += 1
            white_percent = white_count/(width * height)
            #print(white_percent)
            sum_pixels = np.sum(all_pixels)/(width * height)
            #print(sum_pixels)
            # A: images with significant white space and light colors
            # B: images without significant white space and dark colors
            if (white_percent >= 0.2) and (sum_pixels >= 150 ): # threshold values found by trial and error
                img_classes.append((i, "A", img_size, width, height))
            else: img_classes.append((i, "B", img_size, width, height))
        except:
            pass
    #print(img_classes)
    return img_classes
