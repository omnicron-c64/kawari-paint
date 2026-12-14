; Text and transient panel feedback live outside the artwork shadow.
ui_str = $f1
ui_text:
    lda ui_text_bg
    jsr duplicate_nibble
    sta ui_text_lut
    lda ui_text_fg
    jsr duplicate_nibble
    sta ui_text_lut+3
    and #$f0
    ora ui_text_bg
    sta ui_text_lut+2
    lda ui_text_lut
    and #$f0
    ora ui_text_fg
    sta ui_text_lut+1
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
ui_text_char:
    ldy #0
    lda (ui_str),y
    bne ui_branch_7
    jmp ui_text_done
ui_branch_7:
    sec
    sbc #32
    and #63
    asl a
    tax
    lda ui_font,x
    sta ui_glyph
    lda ui_font+1,x
    sta ui_glyph+1
    lda #0
    sta ui_glyph_row
ui_text_row:
    lda ui_glyph+1
    lsr a
    lsr a
    lsr a
    lsr a
    and #7
    sta ui_glyph_bits
    lda ui_text_y
    clc
    adc ui_glyph_row
    tax
    lda row_lo,x
    clc
    adc ui_text_x
    sta $d039
    lda row_hi,x
    adc #0
    clc
    adc canvas_base
    sta $d03a
    lda ui_glyph_bits
    lsr a
    tax
    lda ui_text_lut,x
    sta $d03b
    lda ui_glyph_bits
    and #1
    asl a
    tax
    lda ui_text_lut,x
    sta $d03b
    asl ui_glyph
    rol ui_glyph+1
    asl ui_glyph
    rol ui_glyph+1
    asl ui_glyph
    rol ui_glyph+1
    inc ui_glyph_row
    lda ui_glyph_row
    cmp #5
    bne ui_text_row
    inc ui_str
    bne ui_text_pointer
    inc ui_str+1
ui_text_pointer:
    inc ui_text_x
    inc ui_text_x
    jmp ui_text_char
ui_text_done:
    lda #0
    sta $d03f
    rts
ui_menu_render:
    jmp menu_cached_render
ui_menu_render_ready:
    lda ui_menu
    beq ui_text_done
    tax
    dex
    lda ui_popup_x,x
    lsr a
    sta ui_menu_byte
    sta ui_byte_x
    lda ui_menu_counts,x
    asl a
    asl a
    asl a
    clc
    adc #4
    sta ui_menu_height
    sta ui_height
    lda #58
    sta ui_width
    lda #0
    ldx #11
    jsr ui_box
    lda ui_menu_byte
    clc
    adc #1
    sta ui_byte_x
    lda #56
    sta ui_width
    lda ui_menu_height
    sec
    sbc #2
    sta ui_height
    lda #$11
    ldx #12
    jsr ui_box
    lda #0
    sta ui_menu_row
ui_menu_draw_row:
    ldx ui_menu
    dex
    lda ui_menu_offsets,x
    clc
    adc ui_menu_row
    tax
    lda ui_menu_enabled,x
    beq ui_menu_gray
    lda #0
    beq ui_menu_ink
ui_menu_gray:
    lda #12
ui_menu_ink:
    sta ui_text_fg
    txa
    asl a
    tax
    lda ui_menu_labels,x
    sta ui_str
    lda ui_menu_labels+1,x
    sta ui_str+1
    lda #1
    sta ui_text_bg
    lda ui_menu_byte
    clc
    adc #2
    sta ui_text_x
    lda ui_menu_row
    asl a
    asl a
    asl a
    clc
    adc #14
    sta ui_text_y
    jsr ui_text
    inc ui_menu_row
    ldx ui_menu
    dex
    lda ui_menu_row
    cmp ui_menu_counts,x
    bne ui_menu_draw_row
    jmp prefs_values
ui_status_text:
    lda #15
    sta ui_text_fg
    lda #11
    sta ui_text_bg
    lda #193
    sta ui_text_y
    jmp ui_text
ui_text_x: .byte 0
ui_text_y: .byte 0
ui_text_fg: .byte 15
ui_text_bg: .byte 11
ui_text_lut: .byte 0,0,0,0
ui_glyph: .word 0
ui_glyph_row: .byte 0
ui_glyph_bits: .byte 0
ui_menu_byte: .byte 0
ui_menu_height: .byte 0
ui_menu_row: .byte 0

ui_require_custom:
    lda ui_custom_selected
    bne ui_require_yes
    lda tool
    cmp #1
    beq ui_require_yes
    clc
    rts
ui_require_yes:
    sec
    rts

display_inside:
    lda ui_visible
    beq display_yes
    lda py
    cmp #14
    bcc display_no
    cmp #182
    bcs display_no
    lda px+1
    beq display_left
    lda px
    cmp #18
    bcs display_no
    sec
    rts
display_left:
    lda px
    cmp #4
    rts
display_no:
    clc
    rts
display_yes:
    sec
    rts


prefs_hex_chars: .text "0123456789ABCDEF"
prefs_digit: .byte 0,0
