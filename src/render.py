import panel as pn
from PIL import Image
from PIL import ImageDraw
import param
import os

def posTerms(top_k_terms_scores_docCard, sorted_rectangles):
    #print("terms to place: ", top_k_terms_scores_docCard)
    #print("sorted rectangles: ", sorted_rectangles)
    term_panes = []
    str_buttons = []
    term_sizes_positions = []
    s_min = 80 # min font size
    s_max = 120 # max font size
    w_min = 0.3
    beta = 1-(s_min/s_max)

    def place_terms(beta, terms_to_place, L_r_sorted):
        #print("terms to place: ", terms_to_place)
        #print("sorted rectangles: ", L_r_sorted)
        #print("beta: ", beta)
        if (beta > 0) and (terms_to_place) and (L_r_sorted): # there are still terms and rectangles to place
        # iterating terms and free space rectangles to position
            for term in terms_to_place: # iterating terms
                # calculate font size
                w_i = term[1]
                scale = (s_min/s_max) + beta * ((w_i-w_min)/(1.0-w_min))
                #print("scale: ", scale)
                font_size = s_max * scale
                #print("font_size: ",font_size)
                # calculate text pane size
                text = term[0][0]
                text_pane_width = int(len(text)*font_size)
                text_pane_height = int(font_size)
                #print("term_pane width: ", text_pane_width)
                #print("term_pane height: ", text_pane_height)
                # iterating free space rectangles
                for rect in L_r_sorted: # iterating rectangles
                    rect_width = rect[1]
                    rect_height = rect[2]
                    # check if term fits in rectangle
                    if (text_pane_width < rect_width) and (text_pane_height < rect_height):
                        #print("term fits in rectangle!")
                        # calculate center position of the rectangle
                        rect_center_x = (rect[0][0][0] + rect[0][1][0])/2
                        rect_center_y = (rect[0][0][1] + rect[0][1][1])/2
                        # calculate start and end pos of the text pane
                        x_start = rect_center_x-(text_pane_width/2)
                        y_start = rect_center_y-(text_pane_height/2)
                        x_end = rect_center_x+(text_pane_width/2)
                        y_end = rect_center_y+(text_pane_height/2)
                        #center_pos = (rect_center_x, rect_center_y)
                        # save font size and start position for term
                        term_sizes_positions.append((term[0], font_size, (x_start, y_start)))
                        # make str_pane and adjust to fit in the scaled rectangle
                        str_pane = pn.widgets.StaticText(
                        value = text,
                        width = int(text_pane_width*0.15),
                        height = int(text_pane_height*0.15),
                        styles={'font-size': f'{int(font_size*0.15)}pt',
                            'position': 'absolute', 
                            'top': f'{int(y_start*0.15)}px', 
                            'left': f'{int(x_start*0.15)}px',
                            #'background-color': 'lightblue',
                            'text-align': 'center'}
                        )
                        term_panes.append(str_pane) # store to use later
                        # create buttons for clicking on the key words
                        str_button = pn.widgets.Button(button_type='default', value=False, button_style='outline', width=int(text_pane_width*0.15), height=int(text_pane_height*0.3), styles={
                            'position': 'absolute',
                            'left': f'{int(x_start*0.15)}px',
                            'top': f'{int(y_start*0.15)}px'
                        })
                        str_buttons.append(str_button)
                        # update free space rectangles
                        # split rectangle like before and remove the old rectangle form L_r
                        pane_rect = ((x_start, y_start), (x_end, y_end)) # the text pane rectangle
                        new_rectangles = []
                        r_T = ((rect[0][0][0], rect[0][0][1]), (rect[0][1][0], pane_rect[0][1]))
                        new_rectangles.append(r_T)
                        r_B = ((rect[0][0][0], pane_rect[1][1]), (rect[0][1][0], rect[0][1][1]))
                        new_rectangles.append(r_B)
                        r_L = ((rect[0][0][0], pane_rect[0][1]), (pane_rect[0][0], pane_rect[1][1]))
                        new_rectangles.append(r_L)
                        r_R = ((pane_rect[1][0], pane_rect[0][1]), (rect[0][1][0], pane_rect[1][1]))
                        new_rectangles.append(r_R)
                        #print(new_rectangles)
                        # add all r_X to L_r_sorted and calculate the values 
                        for new_rect in new_rectangles:
                            width = new_rect[1][0] - new_rect[0][0]
                            height = new_rect[1][1] - new_rect[0][1]
                            size = (width * height)
                            if size > 0:
                                L_r_sorted.append((new_rect, width, height, size))
                        # remove rect
                        #print("rect to remove: ", rect)
                        L_r_sorted.remove(rect) # to remove the used rectangle from L_r_sorted
                        L_r_sorted = sorted(L_r_sorted, key = lambda x: -x[3]) # sort by size again
                        #print("L_r_sorted without fitting rectangle: ", L_r_sorted)
                        # remove term
                        #print("term to remove: ", term)
                        terms_to_place.remove(term) # to remove the placed term from terms_to_place
                        #print("term list after removing: ", terms_to_place)
                        # break the rectangle loop and go to the next term
                        break;
                    # to else part of if term fits in rectangle
                    # else: 
                        #print("term does not fit in this rectangle!")
            # after iterating all terms and rectangles, reduce beta and call place_terms again
            #print("reducing beta and calling place_terms again")
            beta -= 0.1
            place_terms(beta, terms_to_place, L_r_sorted)
        # if all terms are placed, break the loop
    place_terms(beta, top_k_terms_scores_docCard, sorted_rectangles)
    return term_sizes_positions, term_panes, str_buttons

def makeOverview(max_x, max_y, filtered_imgs, L_r, background_col, img_positions):
    workdir = 'extracted_images'
    pn.extension()
    # DIN A4 size: 2480 x 3508
    overview = Image.new(mode='RGB', size=(max_x, max_y))
    index = 0
    for img in filtered_imgs:
        #print(os.path.join(workdir,'resized_img-%i.png' % img[0]))
        image = Image.open(os.path.join(workdir,'resized_img-%i.png' % img[0]))
        overview.paste(image, img_positions[index])
        index += 1
    draw = ImageDraw.Draw(overview)
    for free_space_rect in L_r:
        draw.rectangle([free_space_rect[0], free_space_rect[1]], fill=(background_col[0], background_col[1], background_col[2])) # color has to be the most occuring color
    #pn.pane.Image(overview).show()
    return overview

def makeImgButtons(filtered_imgs, tooltips, img_positions, stem):
    # problems with css background image
    workdir = 'extracted_images'
    pn.extension()
    img_panes = []
    img_buttons = []
    for i,img in enumerate(filtered_imgs):
        url = workdir + '/' + stem + '-resized_img-%i.png' % img[0]
        #print(url)
        pos = img_positions[i]
        pos_x = int(pos[0] * 0.15)
        pos_y = int(pos[1] * 0.15)
        changed_width = int(img[3] * 0.15)
        changed_height = int(img[4] * 0.15)
        img_pane = pn.pane.Image(f'{url}', width=changed_width, height=changed_height, styles={
            'position': 'absolute',
            'left': f'{pos_x}px', # x distance from left edge
            'top': f'{pos_y}px' # y distance from top edge
        })
        img_button = pn.widgets.Button(button_type='default', description=tooltips[i], button_style='outline', width=changed_width, height=changed_height, styles={
        'position': 'absolute',
        'left': f'{pos_x}px', # x distance from left edge
        'top': f'{pos_y}px' # y distance from top edge
        })
        img_panes.append(img_pane)
        img_buttons.append(img_button)
    #print(img_buttons)
    return img_buttons, img_panes

# USE STATE TO MARK WHICH DOCCARD IS CLICKED AND ACTIVE!!!!!!!!!!!!!!!!
class DCState(param.Parameterized):
    active_dc = param.String(default=None)
dc_state = DCState()

def createDocCard(doc, authors, title, background_col, background_col_str, abstract_tooltip, max_x, max_y, L_r, img_buttons, img_panes, term_panes, str_buttons, terms_colors, img_pages, stem):
    pn.extension()
    page_index = 0
    button_list = []
    button_count = len(doc)

    dc_id = stem

    # buttons on the left
    overview_button = pn.widgets.Button(name='Overview', description=abstract_tooltip, value=True, button_type='default', button_style='outline', width=77, height=32, styles={'background': background_col_str, 'border-radius': '5px', 'font-family': 'Tahoma, sans-serif' '!important'})
    for page_index in range(1, button_count+1):
        page_button = pn.widgets.Button(name=str(page_index), value=False, button_type='default', button_style='outline', width=77, height=32, styles={'background': 'white', 'border-radius': '5px', 'font-family': 'Tahoma, sans-serif' '!important'})
        button_list.append(page_button)
    pageNav = pn.Column(
            overview_button, 
            *button_list)
    # free space rectangles
    im = Image.new(mode='RGB', size=(int(max_x*0.15), int(max_y*0.15)), color=(background_col[0], background_col[1], background_col[2]))
    draw = ImageDraw.Draw(im)
    for free_space_rect in L_r:
        start_pos = free_space_rect[0]
        end_pos = free_space_rect[1]
        x1 = start_pos[0]*0.15
        y1 = start_pos[1]*0.15
        x2 = end_pos[0]*0.15
        y2 = end_pos[1]*0.15
        draw.rectangle([(x1,y1), (x2,y2)], fill=(background_col[0], background_col[1], background_col[2]))
    # handle buttons
    mainbox_buttons = button_list + img_buttons + str_buttons
    buttonbox_buttons = button_list + img_buttons + str_buttons

    def main_box(overviewButtonValue, *buttonValues):
        if overviewButtonValue:
            for button in str_buttons:
                button.button_type='default'
            for button in button_list:
                    button.styles={'background': 'white'}
            overview_button.styles={'background': background_col_str}
            return overview
        for i, val in enumerate(buttonValues):
            if val:
                if i < len(button_list): # page button clicked
                    return pn.pane.Image(f'extracted_pages/{stem}-page-{i+1}.png', width=int(max_x*0.15), height=int(max_y*0.15))
                if i >= len(button_list) and i < (len(button_list) + len(img_buttons)): # img buttons clicked
                    pageNumber = img_pages[i-len(button_list)]
                    return pn.pane.Image(f'extracted_pages/{stem}-page-{pageNumber}.png', width=int(max_x*0.15), height=int(max_y*0.15))
                if i >= (len(button_list) + len(img_buttons)): # key word buttons clicked
                    for button in str_buttons:
                        button.button_type='default'
                    clicked_word_index = i-(len(button_list) + len(img_buttons))
                    clicked_button = mainbox_buttons[i]
                    clicked_button.button_type='warning'
                    ov = pn.Column(pn.pane.Image(im),
                            *(img_panes),
                            *(img_buttons), 
                            *(term_panes), 
                            *(str_buttons),
                            width = int(max_x*0.15), height = int(max_y*0.15) )
                    return ov
        return overview 

    def button_box(overviewButtonValue, *buttonValues):
        if overviewButtonValue:
            return pageNav
        for i, val in enumerate(buttonValues):
            if val:
                for button in button_list:
                    button.styles={'background': 'white'}
                if i < len(button_list): # page buttons clicked
                    overview_button.styles={'background': 'white'}
                    clicked_button = button_list[i]
                    clicked_button.styles={'background': background_col_str}
                    nav = pn.Column(
                            overview_button, 
                            *button_list)
                    return nav
                if i >= len(button_list) and i < (len(button_list) + len(img_buttons)): # img buttons clicked
                    overview_button.styles={'background': 'white'}
                    pageNumber = img_pages[i-len(button_list)]
                    clicked_button = button_list[pageNumber-1]
                    clicked_button.styles={'background': background_col_str}
                    navi = pn.Column(
                            overview_button, 
                            *button_list)
                    return navi
                if i >= (len(button_list) + len(img_buttons)): # key word buttons clicked
                    clicked_word_number = i-(len(button_list) + len(img_buttons)) + 1
                    sliced_terms_colors = terms_colors[((clicked_word_number-1)*len(button_list)):(clicked_word_number*len(button_list))]
                    for i, button in enumerate(button_list):
                        term_page_i = sliced_terms_colors[i]
                        col_term_page_i = term_page_i[1]
                        rgb = []
                        rgb.append(col_term_page_i[0]) # r
                        rgb.append(col_term_page_i[1]) # g
                        rgb.append(col_term_page_i[2]) # b
                        rgb_str = 'rgb('
                        i = 0
                        for col in rgb:
                            if i < 2:
                                rgb_str += str(col) + ','
                            else:
                                rgb_str += str(col)
                            i += 1
                        rgb_str += ')'
                        button.styles={'background': rgb_str}
                    navigation = pn.Column(
                            overview_button, 
                            *button_list)
                    return navigation
        return pageNav

    # create Document Card
    overview = pn.Column(pn.pane.Image(im),
                        *(img_panes),
                        *(img_buttons),
                        *(term_panes), 
                        *(str_buttons),
                        width = int(max_x*0.15), height = int(max_y*0.15) )

    # docCard = pn.Row(pn.Column(pn.widgets.StaticText(value=title, width = int(max_x*0.15), styles={'background': 'white', 'font-size': '12pt', 'border': '2px solid ' + background_col_str, 'border-radius': '15px', 'padding': '20px', 'font-family': 'Tahoma, sans-serif', 'text-align': 'center'}),
    #                     pn.bind(main_box, overview_button, *mainbox_buttons), 
    #                     pn.widgets.StaticText(value=authors, width = int(max_x*0.15), styles={'background': 'white', 'font-size': '12pt', 'border': '2px solid ' + background_col_str, 'border-radius': '15px', 'padding': '20px', 'font-family': 'Tahoma, sans-serif', 'text-align': 'center'})), 
    #                 pn.Column(pn.Row(pn.Spacer(styles=dict(background='yellow'))), pn.bind(button_box, overview_button, *buttonbox_buttons), pn.Row(pn.Spacer(styles=dict(background='blue')))))

    # return docCard
    # # return pn.Row(
    # #     docCard,
    # #     sizing_mode="stretch_width"
    # # )

    # to make the docCard interactive and highlightable!!!!!!!!!!!!!!!!!!!!
    # you should touch the buttons above to see the effect!!!!!!!!!!!!!!!!!
    title_widget = pn.widgets.Button(
        name=title,
        button_type="default",
        width=int(max_x*0.15),
        styles={
            'background': 'white',
            'font-size': '12pt',
            'border': '2px solid ' + background_col_str,
            'border-radius': '15px',
            'padding': '20px',
            'font-family': 'Tahoma, sans-serif',
            'text-align': 'center'
        }
    )
    title_widget.on_click(
        lambda e: setattr(dc_state, "active_dc", stem)
    )
    authors_widget = pn.widgets.StaticText(
        value=authors,
        width=int(max_x * 0.15),
        styles={
            'background': 'white',
            'font-size': '12pt',
            'border': '2px solid ' + background_col_str,
            'border-radius': '15px',
            'padding': '20px',
            'font-family': 'Tahoma, sans-serif',
            'text-align': 'center'
        }
    )

    # this is the kernel of making the docCard highlightable!!!!!!!!!!!!!!
    @pn.depends(dc_state.param.active_dc)
    def styled_doccard(active_dc):
        is_active = (active_dc == dc_id)
        border_col = background_col_str if is_active else "#CCCCCC"
        shadow = "0 0 14px 6px rgba(64,158,255,0.6)" if is_active else "none"
        opacity = 1.0 if is_active or active_dc is None else 0.25
        return pn.Row(
            pn.Column(
                title_widget,
                pn.bind(main_box, overview_button, *mainbox_buttons),
                authors_widget
            ),
            pn.Column(
                pn.Row(pn.Spacer()),
                pn.bind(button_box, overview_button, *buttonbox_buttons),
                pn.Row(pn.Spacer())
            ),
            styles={
                "border": f"4px solid {border_col}" if is_active else "1px solid #DDD",
                "box-shadow": shadow,
                "border-radius": "12px",
                "padding": "10px",
                "margin": "8px",
                "opacity": str(opacity),
                "transition": "all 1s linear"
            }
        )

    # the return value is changed to the function styled_doccard!!!!!!!!!!!!!!!!!!!!!!
    # instead of pn.Row!!!!!!!!!!!!!!!!!!!!!!!!!!!
    return styled_doccard
