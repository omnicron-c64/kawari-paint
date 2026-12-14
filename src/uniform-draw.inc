; Fill the whole document through the existing row compositor. Chrome never
; disappears during a uniform fill, and contained rows use FPGA block fill.
uniform_draw:
    lda #0
    sta fill_left
    sta fill_left+1
    sta fill_row
    sta geometry_no_display
    lda #63
    sta fill_right
    lda #1
    sta fill_right+1
    lda #199
    sta fill_bottom
    jmp filled_x_ready
