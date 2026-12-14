; Source coordinates always address layer records; display pixels are never art.
fb_paint:
    jsr layer_can_paint
    bcc fb_paint_allowed
    rts
fb_paint_allowed:
    lda fb_stroke_button
    and #2
    sta shade_direction
    lda buttons
    and #1
    beq fb_paint_background
    lda foreground
    bne fb_paint_ink
    beq fb_paint_ink
fb_paint_background:
    lda background
fb_paint_ink:
    sta fb_ink
    lda #0
    sta fb_point_count
    sta fb_changed
    jsr fb_dirty_reset
    lda fb_path_active
    bne fb_line_from_previous
    lda fb_map_x
    sta fb_last_x
    lda fb_map_y
    sta fb_last_y
fb_line_from_previous:
    lda fb_last_x
    sta fb_draw_x
    lda fb_last_y
    sta fb_draw_y
    lda #1
    sta fb_step_x
    sta fb_step_y
    lda fb_map_x
    sec
    sbc fb_draw_x
    bcs fb_dx_positive
    eor #255
    clc
    adc #1
    ldx #255
    stx fb_step_x
fb_dx_positive:
    sta fb_dx
    lda fb_map_y
    sec
    sbc fb_draw_y
    bcs fb_dy_positive
    eor #255
    clc
    adc #1
    ldx #255
    stx fb_step_y
fb_dy_positive:
    eor #255
    clc
    adc #1
    sta fb_dy
    clc
    adc fb_dx
    sta fb_error
fb_line_pixel:
    lda fb_draw_x
    clc
    adc fb_origin_x
    sta fb_doc_x
    lda fb_origin_x+1
    adc #0
    sta fb_doc_x+1
    lda fb_draw_y
    clc
    adc fb_origin_y
    sta fb_doc_y
    jsr fb_dab
    lda fb_draw_x
    cmp fb_map_x
    bne fb_line_continue
    lda fb_draw_y
    cmp fb_map_y
    beq fb_line_done
fb_line_continue:
    lda fb_error
    asl a
    sta fb_e2
    eor #$80
    sta fb_biased
    lda fb_dy
    eor #$80
    cmp fb_biased
    bcc fb_line_step_x
    beq fb_line_step_x
    jmp fb_line_test_y
fb_line_step_x:
    lda fb_error
    clc
    adc fb_dy
    sta fb_error
    lda fb_draw_x
    clc
    adc fb_step_x
    sta fb_draw_x
fb_line_test_y:
    lda fb_dx
    eor #$80
    cmp fb_biased
    bcc fb_line_pixel
    lda fb_error
    clc
    adc fb_dx
    sta fb_error
    lda fb_draw_y
    clc
    adc fb_step_y
    sta fb_draw_y
    jmp fb_line_pixel
fb_line_done:
    lda fb_map_x
    sta fb_last_x
    lda fb_map_y
    sta fb_last_y
    lda #1
    sta fb_path_active
    jmp fb_finish_edit
fb_paint_done:
    rts
fb_put_pixel:
    lda fb_doc_x
    sta fb_read_x
    lda fb_doc_x+1
    sta fb_read_x+1
    lda fb_doc_y
    sta fb_read_y
    jsr fb_row_offset
    lda fb_offset
    sta fb_pixel_offset
    lda fb_offset+1
    sta fb_pixel_offset+1
    lda #1
    sta fb_length
    lda layer_active
    clc
    adc #2
    ldx #$91
    jsr fb_dma
    lda $4100
    sta fb_old_pixel
    lda fb_doc_x
    and #1
    bne fb_new_low
    lda fb_ink
    asl a
    asl a
    asl a
    asl a
    sta fb_new_pixel
    lda fb_old_pixel
    and #15
    ora fb_new_pixel
    bne fb_new_ready
    beq fb_new_ready
fb_new_low:
    lda fb_old_pixel
    and #$f0
    ora fb_ink
fb_new_ready:
    sta fb_new_pixel
    lda fb_pixel_offset+1
    sta fb_offset+1
    lda fb_pixel_offset
    lsr fb_offset+1
    ror a
    lsr fb_offset+1
    ror a
    sta fb_offset
    lda fb_offset+1
    clc
    adc #$7d
    sta fb_offset+1
    lda fb_offset
    sta fb_coverage_offset
    lda fb_offset+1
    sta fb_coverage_offset+1
    lda fb_doc_x
    and #7
    tax
    lda layer_mask_bits,x
    sta fb_coverage_bit
    lda layer_active
    clc
    adc #2
    ldx #$91
    jsr fb_dma
    lda $4100
    sta fb_old_coverage
    lda layer_erase
    beq fb_put_opaque
    lda fb_old_coverage
    and fb_coverage_bit
    bne wide_fatbits_edit_8
    jmp fb_put_no_change
wide_fatbits_edit_8:
    lda fb_old_coverage
    eor fb_coverage_bit
    sta fb_new_coverage
    lda fb_old_pixel
    sta fb_new_pixel
    jmp fb_put_commit
fb_put_opaque:
    lda shade_mode
    beq fb_shade_done
    lda gradient_mode
    bne fb_shade_done
    lda fb_old_coverage
    and fb_coverage_bit
    beq fb_shade_skip
    lda fb_old_pixel
    ldx fb_doc_x
    txa
    and #1
    bne fb_shade_low
    lda fb_old_pixel
    lsr a
    lsr a
    lsr a
    lsr a
    jmp fb_shade_apply
fb_shade_low:
    lda fb_old_pixel
    and #15
fb_shade_apply:
    jsr shade_index
    bcs fb_shade_skip
    sta fb_ink
    lda fb_doc_x
    and #1
    bne fb_shade_pack_low
    lda fb_ink
    asl a
    asl a
    asl a
    asl a
    sta fb_new_pixel
    lda fb_old_pixel
    and #15
    ora fb_new_pixel
    jmp fb_shade_store
fb_shade_pack_low:
    lda fb_old_pixel
    and #$f0
    ora fb_ink
fb_shade_store:
    sta fb_new_pixel
    jmp fb_shade_done
fb_shade_skip:
    jmp fb_put_no_change
fb_shade_done:
    lda fb_old_coverage
    ora fb_coverage_bit
    sta fb_new_coverage
    cmp fb_old_coverage
    bne fb_put_commit
    lda fb_new_pixel
    cmp fb_old_pixel
    bne fb_wide_new_0
    jmp fb_put_no_change
fb_wide_new_0:
fb_put_commit:
    lda fb_stroke
    bne fb_put_have_undo
    jsr snapshot_from_reu
    lda #1
    sta fb_stroke
fb_put_have_undo:
    lda fb_new_pixel
    sta $4100
    lda fb_pixel_offset
    sta fb_offset
    lda fb_pixel_offset+1
    sta fb_offset+1
    lda #1
    sta fb_length
    lda layer_active
    clc
    adc #2
    ldx #$90
    jsr fb_dma
    lda fb_new_coverage
    sta $4100
    lda fb_coverage_offset
    sta fb_offset
    lda fb_coverage_offset+1
    sta fb_offset+1
    lda layer_active
    clc
    adc #2
    ldx #$90
    jsr fb_dma
    lda fb_doc_x+1
    lsr a
    lda fb_doc_x
    ror a
    jsr layer_dirty_column
    lda fb_doc_y
    jsr layer_dirty_row
    lda #1
    sta fb_changed
    lda fb_doc_y
    cmp fb_dirty_top
    bcs fb_dirty_bottom_test
    sta fb_dirty_top
fb_dirty_bottom_test:
    cmp fb_dirty_bottom
    bcc fb_dirty_x
    sta fb_dirty_bottom
fb_dirty_x:
    lda fb_doc_x
    sec
    sbc fb_dirty_left
    lda fb_doc_x+1
    sbc fb_dirty_left+1
    bcs fb_dirty_right_test
    lda fb_doc_x
    sta fb_dirty_left
    lda fb_doc_x+1
    sta fb_dirty_left+1
fb_dirty_right_test:
    lda fb_dirty_right
    sec
    sbc fb_doc_x
    lda fb_dirty_right+1
    sbc fb_doc_x+1
    bcs fb_put_mark_cell
    lda fb_doc_x
    sta fb_dirty_right
    lda fb_doc_x+1
    sta fb_dirty_right+1
fb_put_mark_cell:
    jsr fb_mark_cell
fb_put_no_change:
    rts
fb_refresh_reference_point:
    lda fb_doc_x
    sec
    sbc fb_ref_x
    sta fb_ref_pixel_x
    lda fb_doc_x+1
    sbc #0
    bne fb_reference_point_done
    lda fb_ref_pixel_x
    cmp #128
    bcs fb_reference_point_done
    lda fb_doc_y
    sec
    sbc fb_ref_y
    cmp #152
    bcs fb_reference_point_done
    clc
    adc #18
    tax
    lda fb_ref_pixel_x
    lsr a
    clc
    adc #2
    clc
    adc row_lo,x
    sta $d039
    lda row_hi,x
    adc canvas_base
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    sta $d03f
    lda fb_pair
    sta $d03b
fb_reference_point_done:
    rts
fb_draw_cell:
    lda fb_cell_x
    sta math_a
    lda #0
    sta math_a+1
    sta math_b+1
    lda fb_scale
    sta math_b
    jsr math_mul
    lda math_result
    clc
    adc #140
    sta fb_screen_x
    lda #0
    adc #0
    sta fb_screen_x+1
    lda fb_cell_y
    sta math_a
    jsr math_mul
    lda math_result
    clc
    adc #18
    sta fb_screen_y
    lda #0
    sta fb_cell_row
fb_cell_row_loop:
    lda fb_screen_y
    clc
    adc fb_cell_row
    tax
    lda fb_screen_x+1
    lsr a
    lda fb_screen_x
    ror a
    clc
    adc row_lo,x
    sta $d039
    lda row_hi,x
    adc canvas_base
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
    lda fb_color
    jsr duplicate_nibble
    sta fb_fill
    lda fb_cell_row
    clc
    adc #1
    cmp fb_scale
    bne fb_cell_fill
    lda fb_grid
    beq fb_cell_fill
    lda #$bb
    sta fb_fill
fb_cell_fill:
    lda fb_scale
    lsr a
    sta fb_repeat
fb_cell_byte:
    lda fb_fill
    dec fb_repeat
    bne fb_cell_emit
    ldx fb_grid
    beq fb_cell_emit
    and #$f0
    ora #11
fb_cell_emit:
    sta $d03b
    lda fb_repeat
    bne fb_cell_byte
    inc fb_cell_row
    lda fb_cell_row
    cmp fb_scale
    bne fb_cell_row_loop
    lda #0
    sta $d03f
    rts
fb_undo:
    jsr fb_cancel_shape
    jsr worker_stop
    lda #0
    sta fb_busy
    jsr reu_history_guard
    bcs fb_undo_done
    lda undo_count
    ora undo_count+1
    beq fb_undo_done
    lda next_slot
    ora next_slot+1
    bne fb_undo_previous
    lda capacity
    sta next_slot
    lda capacity+1
    sta next_slot+1
fb_undo_previous:
    lda next_slot
    bne fb_undo_low
    dec next_slot+1
fb_undo_low:
    dec next_slot
    lda next_slot
    sta slot
    lda next_slot+1
    sta slot+1
    jsr layer_history_restore
    lda undo_count
    bne fb_undo_count
    dec undo_count+1
fb_undo_count:
    dec undo_count
    jsr layer_dirty_all
    jsr layer_compose
    jsr render_status
fb_undo_done:
    jmp fb_request_render
fb_ink: .byte 1
fb_last_x: .byte 0
fb_last_y: .byte 0
fb_draw_x: .byte 0
fb_draw_y: .byte 0
fb_step_x: .byte 1
fb_step_y: .byte 1
fb_dx: .byte 0
fb_dy: .byte 0
fb_error: .byte 0
fb_e2: .byte 0
fb_biased: .byte 0
fb_point_count: .byte 0
fb_point_index: .byte 0
fb_pixel_offset: .word 0
fb_coverage_offset: .word 0
fb_coverage_bit: .byte 0
fb_old_pixel: .byte 0
fb_new_pixel: .byte 0
fb_old_coverage: .byte 0
fb_new_coverage: .byte 0
fb_ref_pixel_x: .byte 0
fb_cell_x: .byte 0
fb_cell_y: .byte 0
fb_screen_x: .word 0
fb_screen_y: .byte 0
fb_cell_row: .byte 0
