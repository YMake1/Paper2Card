import os
import colorsys
from PIL import Image
from collections import Counter
from bokeh.models import Tooltip
import math
import rpack
# from rectpack import newPacker
import matplotlib as mpl
import matplotlib.cm as cm

def selectImages(img_classes):
    # sort images
    sorted_imgs = sorted(img_classes, key=lambda x: x[2], reverse=True)
    #print(sorted_imgs)
    # take first 4 imgs and look if each class is represented
    classes = []
    selected_imgs = []
    if len(sorted_imgs) < 4:
        img_count = len(sorted_imgs)
    else: img_count = 4
    for i in range(img_count):
        classes.append(sorted_imgs[i][1])
        selected_imgs.append(sorted_imgs[i])
    # if a class is not represented, discard last img and take largest img of missing class
    found = False
    if ("A" not in classes):
        for img in sorted_imgs:
            if img[1] == "A":
                del classes[3]
                del selected_imgs[3]
                missing_img = img
                found = True
                break;
        if found:
            classes.append(missing_img[1])
            selected_imgs.append(missing_img)
    if ("B" not in classes):
        for img in sorted_imgs:
            if img[1] == "B":
                del classes[3]
                del selected_imgs[3]
                missing_img = img
                found = True
                break;
        if found:
            classes.append(missing_img[1])
            selected_imgs.append(missing_img)
    #selected_imgs.append((2, 'B', 1234))
    #print(selected_imgs)
    # if an area of an img is smaller than 25% of the largest img -> discard
    filtered_imgs = []
    if selected_imgs:
        largest_img = selected_imgs[0]
        for img in selected_imgs:
            if img[2] >= (0.01 * largest_img[2]):
                filtered_imgs.append(img)
        #print(filtered_imgs)
    return filtered_imgs

def getBackgroundColor(filtered_imgs, stem):
    workdir = 'extracted_images'
    h_values = []
    for img in filtered_imgs:
        image = Image.open(os.path.join(workdir, stem + '-img-%i.png' % img[0]))
        pixels = image.load() 
        width, height = image.size
        for x in range(width):
            for y in range(height):
                rgb_pixel = pixels[x, y]
                hsv_pixel = colorsys.rgb_to_hsv(rgb_pixel[0],rgb_pixel[1],rgb_pixel[2])
                if hsv_pixel[1] != 0.0:
                    h_values.append(hsv_pixel[0])
    counts = Counter(h_values) 
    most_freq_h, the_count = counts.most_common(1)[0] 
    #print(most_freq_h)
    def hsv2rgb(h,s,v):
        return tuple(round(i * 255) for i in colorsys.hsv_to_rgb(h,s,v))
    background_col = hsv2rgb(most_freq_h, 0.1, 1)
    #print(background_col)
    # set background string
    background_col_str = 'rgb('
    i = 0
    for col in background_col:
        if i<2:
            background_col_str += str(col) + ','
        else:
            background_col_str += str(col)
        i += 1
    background_col_str += ')'
    return background_col, background_col_str

# THIS FUNCTION USES rpack INSTEAD OF rectpack
def getImagePositions(filtered_imgs):
    img_sizes = []
    for img in filtered_imgs:
        img_sizes.append((img[3]+50, img[4]+50))
    #print(img_sizes)
    img_positions = rpack.pack(img_sizes)
    #print(img_positions)
    # img positions with upper left and bottom right corner
    img_positions_extended = []
    index = 0
    for pos in img_positions:
        x_pos = pos[0]
        y_pos = pos[1]
        width = filtered_imgs[index][3]
        height = filtered_imgs[index][4]
        img_positions_extended.append(((pos), (x_pos + width, y_pos + height)))
        index += 1
    return img_positions, img_positions_extended

# def getImagePositions(filtered_imgs):
#     img_sizes = []
#     for img in filtered_imgs:
#         img_sizes.append((img[3] + 50, img[4] + 50))
#     packer = newPacker(rotation=False)
#     for w, h in img_sizes:
#         packer.add_rect(w, h)
#     packer.add_bin(10000, 10000)
#     packer.pack()
#     # (bin_id, x, y, w, h)
#     rects = packer.rect_list()
#     img_positions = [(x, y) for (_, x, y, *_) in rects]
#     img_positions_extended = []
#     for index, pos in enumerate(img_positions):
#         x_pos, y_pos = pos
#         width = filtered_imgs[index][3]
#         height = filtered_imgs[index][4]
#         img_positions_extended.append(
#             ((x_pos, y_pos), (x_pos + width, y_pos + height))
#         )
#     return img_positions, img_positions_extended

def getDocCardWidthHeight(img_positions):
    # get the max height and width for the doccard
    max_x = 0
    max_y = 0
    index = 0
    for pos in img_positions:
        endpos = pos[1]
        x = endpos[0]
        y = endpos[1]
        # img farthest to the right
        if x >= max_x:
            max_x = x
            max_x_img = index
        # img farthest to the bottom
        if y >= max_y:
            max_y = y
            max_y_img = index
        index += 1
    if max_x < 2480:
        max_x = 2480
    if max_y < 3508:
        max_y = 3508
    return max_x, max_y

def getFreeSpaceRect(img_positions, max_x, max_y):
    L_i = img_positions
    L_r = [((0,0),(max_x, max_y))]        # free space rectangles, initialized with DC bounding box
    for i in L_i: # for all images
        #print("i: ",i)
        for r in L_r: # for all free rects
            #print("r: ",r)
            # if image is contained in free rect
            if (r[0][0] <= i[0][0]) and (i[1][0] <= r[1][0]) and (r[0][1] <= i[0][1]) and (i[1][1] <= r[1][1]):
                #print("yes")
                # split r in four new rectangles
                r_T = ((r[0][0], r[0][1]), (r[1][0], i[0][1]))
                #print("r_T: ",r_T)
                r_B = ((r[0][0], i[1][1]), (r[1][0], r[1][1]))
                #print("r_B: ",r_B)
                r_L = ((r[0][0], i[0][1]), (i[0][0], i[1][1]))
                #print("r_L: ",r_L)
                r_R = ((i[1][0], i[0][1]), (r[1][0], i[1][1]))
                #print("r_R: ",r_R)
                # add all r_X to L_r
                L_r.append(r_T)
                L_r.append(r_B)
                L_r.append(r_L)
                L_r.append(r_R)
                # remove r from L_r
                L_r.remove(r)
    return L_r

def sortRectangles(L_r):
    # sort free space rectangles by dec size
    L_r_size = []
    for rect in L_r:
        width = rect[1][0] - rect[0][0]
        height = rect[1][1] - rect[0][1]
        size = (width * height)
        if size > 0:
            L_r_size.append((rect, width, height, size))
    L_r_sorted = sorted(L_r_size, key = lambda x: -x[3])
    return L_r_sorted

def getTooltipsPageNumbs(filtered_imgs, resized_data, abstract):
    img_tooltips = []
    img_pages = []
    for filtered_img in filtered_imgs:
        for resized_img in resized_data:
            if filtered_img[0] == resized_img[0]:
                img_tooltips.append(resized_img[3])
                img_pages.append(resized_img[4])
    #print(img_pages)
    tooltips_text = []
    tooltips = []
    for fig_description in img_tooltips:
        description = ''
        for sentence in fig_description:
            description += sentence[0]
        tooltips_text.append(description)
    #print(tooltips_text)
    for text in tooltips_text:
        tooltips.append(Tooltip(content=str(text), position="right", styles={'width': '300px'}))
    #print(tooltips)
    abstract_tooltip = Tooltip(content=str(abstract), position="bottom", styles={'width': '300px'})
    return img_pages, tooltips, abstract_tooltip

def find_top_k_terms(k, terms_and_scores):
    #print("input: ", terms_and_scores)
    terms_and_scores = sorted(terms_and_scores, key=lambda x: x[1], reverse=True)
    #print("after sorting: ", terms_and_scores)
    top_k_terms_scores = terms_and_scores[:k]
    # keep more specific compound nouns
    output = top_k_terms_scores.copy()
    for term in top_k_terms_scores:
        #print("aktueller term: ", term[0])
        top_k_terms_scores_copy = top_k_terms_scores.copy() # copy the list without term
        top_k_terms_scores_copy.remove(term)
        term_length = len(term[0])
        #print("term lenght: ", term_length)
        for term_copy in top_k_terms_scores_copy: # compare with other terms
            if len(term[0]) <= len(term_copy[0]):
                #print("is included in another term?: ", term_copy[0][-term_length:])
                if (term_copy[0][-term_length:] == term[0]):  # if term is included in term_copy
                    #print("it is included in another term!")
                    output.remove(term)
                    terms_and_scores.remove(term)
                    break
    #print("output: ", output)
    top_k_terms = []
    for terms in output:
        top_k_terms.append(terms[0])
    return top_k_terms, output

def find_top_k_terms_docCard(n, max_x, max_y, filtered_imgs, terms_and_scores):
    # max number of key terms =  n
    a_dc = max_x * max_y
    a_img = 0
    for img in filtered_imgs:
        width = img[3]
        height = img[4]
        size = width * height
        a_img += size
    # k = math.floor(n*((a_dc-a_img)/a_dc))
    # do not let k be too small
    ratio = (a_dc - a_img) / a_dc
    k = math.floor(n * (ratio ** 0.5))
    k = max(k, 5)
    #print("k: ", k)
    top_k_terms, top_k_terms_scores = find_top_k_terms(k, terms_and_scores)
    #print(top_k_terms)
    #print(top_k_terms_scores)
    return top_k_terms, top_k_terms_scores

def countTermAmount(pages_text, term_sizes_positions):
    terms_amount = []
    for term_info in term_sizes_positions:
        page_number = 1
        for page_text in pages_text:
            count = page_text.count(term_info[0][0])
            terms_amount.append((term_info[0][0], count, page_number))
            page_number += 1
    #print("terms amount: ", terms_amount)
    min_of_terms = 0
    max_of_terms = max(terms_amount, key=lambda term: term[1])
    # normalize term amount
    terms_amount_norm = []
    min_amount = min_of_terms
    max_amount = max_of_terms[1]
    for term in terms_amount:
        amount = term[1]
        amount_norm = (amount - min_amount) / (max_amount - min_amount)
        terms_amount_norm.append((term[0], amount_norm, term[2]))
    #print(terms_amount_norm)
    return terms_amount_norm, terms_amount, min_amount, max_amount

def getTermColors(terms_amount_norm, terms_amount, min_amount, max_amount):
    norm_words = mpl.colors.Normalize(vmin=min_amount, vmax=max_amount)
    cmap_words = cm.RdPu
    m = cm.ScalarMappable(norm=norm_words, cmap=cmap_words)
    terms_colors = []
    for term in terms_amount:
        color = m.to_rgba(term[1])
        rgb = []
        for value in color:
            value *= 255
            rgb.append(value)
        terms_colors.append((term[0], rgb, term[2]))
    return terms_colors
