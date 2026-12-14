gradient_span:
    lda ink
    sta gradient_saved_ink
    lda gradient_mode
    beq gradient_span_rows
    lda tool
    cmp #5
    bne gradient_span_rows
    jsr gradient_prepare_rect
gradient_span_rows:
    lda fill_row
    sta gradient_row
gradient_span_row:
    lda fill_left
    sta gradient_x
    lda fill_left+1
    sta gradient_x+1
gradient_span_pixel:
    lda gradient_x
    sta px
    lda gradient_x+1
    sta px+1
    lda gradient_row
    sta py
    lda gradient_mode
    beq gradient_span_ink
    jsr gradient_color
    sta ink
gradient_span_ink:
    lda fb_active
    beq gradient_plot_native
    jsr gradient_plot_fb
    jmp gradient_span_next
gradient_plot_native:
    jsr plot
gradient_span_next:
    lda gradient_x
    cmp fill_right
    bne gradient_step_x
    lda gradient_x+1
    cmp fill_right+1
    beq gradient_row_done
gradient_step_x:
    inc gradient_x
    bne gradient_span_pixel
    inc gradient_x+1
    jmp gradient_span_pixel
gradient_row_done:
    lda gradient_row
    cmp fill_bottom
    beq gradient_span_done
    inc gradient_row
    jmp gradient_span_row
gradient_span_done:
    lda gradient_saved_ink
    sta ink
    rts
gradient_plot_fb:
    jmp (fb_gradient_vector)
