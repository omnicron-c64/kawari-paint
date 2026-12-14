.include "build/resident-equates.inc"
.org $cb00
um_entry:
    lda ui_module_action
    asl a
    tay
    lda um_actions,y
    sta um_jump+1
    lda um_actions+1,y
    sta um_jump+2
    ldx ui_module_arg
um_jump:
    jmp $ffff
um_actions: .word um_render_ui,um_menu_capture,um_menu_region_copy,um_ui_cache_save,um_ui_cache_show,um_layer_display_cached,um_menu_cached_render,um_toggle_ui,um_status_presets
um_render_ui:
    lda ui_visible
    bne chrome_begin
    rts
chrome_begin:
chrome_loaded:
    jsr um_verify_chrome
    bcc um_chrome_valid
    rts
um_chrome_valid:
    lda #0
    sta um_source_page
    jsr um_refill
    lda #<chrome_stream
    sta ptr
    lda #>chrome_stream
    sta ptr+1
    lda #0
    sta $d035
    sta $d036
    sta $d039
    sta chrome_col
    sta chrome_row
    lda canvas_base
    sta $d03a
    lda #5
    sta $d03f
chrome_next:
    jsr um_stream_byte
    bne chrome_token
    jmp chrome_end
chrome_token:
    bmi chrome_match
    sta chrome_count
    lda #0
    sta chrome_count+1
chrome_literal:
    jsr um_stream_byte
    jsr chrome_emit
    jsr chrome_decrement
    bne chrome_literal
    beq chrome_next
chrome_match:
    cmp #128
    bne chrome_short_length
    jsr um_stream_byte
    sta chrome_count
    jsr um_stream_byte
    sta chrome_count+1
    jmp chrome_source
chrome_short_length:
    sec
    sbc #126
    sta chrome_count
    lda #0
    sta chrome_count+1
chrome_source:
    jsr um_stream_byte
    beq chrome_absolute
    sta addr
    lda $d039
    sec
    sbc addr
    sta $d03c
    sta math_a
    lda $d03a
    sbc #0
    sta $d03d
    sec
    sbc canvas_base
    sta math_a+1
    lda #160
    sta math_b
    lda #0
    sta math_b+1
    jsr math_div
    lda math_result
    sta chrome_row+3
    lda $d030
    sta chrome_col+3
    jmp chrome_copy_byte
chrome_absolute:
    jsr um_stream_byte
    sta chrome_row+3
    tax
    jsr um_stream_byte
    sta chrome_col+3
    clc
    adc row_lo,x
    sta $d03c
    lda row_hi,x
    adc #0
    clc
    adc canvas_base
    sta $d03d
chrome_copy_byte:
    lda $d03e
    pha
    ldx #3
    jsr chrome_advance
    pla
    jsr chrome_emit
    jsr chrome_decrement
    bne chrome_copy_byte
    jmp chrome_next
chrome_end:
    lda #0
    sta $d03f
    jsr render_status
    rts
chrome_emit:
    sta $d03b
    ldx #0
chrome_advance:
    inc chrome_col,x
    lda chrome_col,x
    cmp #160
    bne chrome_skip_check
    lda #0
    sta chrome_col,x
    inc chrome_row,x
    rts
chrome_skip_check:
    cmp #2
    bne chrome_advance_done
    lda chrome_row,x
    cmp #14
    bcc chrome_advance_done
    cmp #182
    bcs chrome_advance_done
    lda #137
    sta chrome_col,x
    lda $d039,x
    clc
    adc #135
    sta $d039,x
    lda $d03a,x
    adc #0
    sta $d03a,x
chrome_advance_done:
    rts
chrome_decrement:
    lda chrome_count
    bne chrome_decrement_low
    dec chrome_count+1
chrome_decrement_low:
    dec chrome_count
    lda chrome_count
    ora chrome_count+1
    rts
chrome_count: .word 0
chrome_col: .byte 0,0,0,0
chrome_row: .byte 0,0,0,0

um_stream_byte:
    lda ptr+1
    cmp #$c9
    bne um_stream_ready
    jsr um_refill
um_stream_ready:
    ldy #0
    lda (ptr),y
    inc ptr
    bne um_stream_done
    inc ptr+1
um_stream_done:
    ora #0
    rts
um_refill:
    lda #0
    sta rk_cpu
    sta rk_offset
    sta rk_length
    sta ptr
    lda #$c8
    sta rk_cpu+1
    sta ptr+1
    lda um_source_page
    sta rk_offset+1
    inc um_source_page
    lda #1
    sta rk_length+1
    lda #$91
    jmp reu_dma
um_source_page: .byte 0

um_menu_cached_render:
    lda ui_menu
    beq menu_render_done
    jsr um_menu_capture
menu_render_done:
    jmp ui_menu_render_ready
; Exact popup backing store in the reserved REU brush scratch object.
; Capture once before drawing; repeated status renders keep the original.
um_menu_capture:
    lda menu_cache_valid
    bne menu_cache_done
    inc menu_cache_valid
    ldx #$90
    jmp um_menu_region_copy
menu_cache_done:
    rts
um_menu_region_copy:
    stx menu_cache_command
    lda #6
    sta menu_cache_owner
    lda #58
    sta menu_cache_width
    ldx ui_menu
    dex
    lda ui_popup_x,x
    lsr a
    sta menu_cache_x
    lda ui_menu_counts,x
    asl a
    asl a
    asl a
    clc
    adc #15
    sta menu_cache_end
    lda #11
    sta menu_cache_y
menu_region_rows:
menu_cache_row:
    ldx menu_cache_y
    lda row_lo,x
    clc
    adc menu_cache_x
    sta rk_object_offset
    sta $d039
    lda row_hi,x
    adc #0
    sta rk_object_offset+1
    clc
    adc canvas_base
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
    lda menu_cache_command
    cmp #$91
    beq menu_cache_dma
    ldx #0
menu_cache_read:
    lda $d03b
    sta $c800,x
    inx
    cpx menu_cache_width
    bne menu_cache_read
menu_cache_dma:
    lda #0
    sta rk_cpu
    sta rk_length+1
    lda #$c8
    sta rk_cpu+1
    lda menu_cache_width
    sta rk_length
    lda menu_cache_owner
    ldx menu_cache_command
    jsr reu_object_dma
    lda menu_cache_command
    cmp #$90
    beq menu_cache_next
    ldx #0
menu_cache_write:
    lda $c800,x
    sta $d03b
    inx
    cpx menu_cache_width
    bne menu_cache_write
menu_cache_next:
    inc menu_cache_y
    lda menu_cache_y
    cmp menu_cache_end
    bne menu_cache_row
    lda #0
    sta $d03f
    rts

; Four edge strips omit every canvas-interior byte. The same coordinates
; address the UI scratch object (6) and clean artwork composite (7).
um_ui_cache_save:
    ldx #$90
    lda #6
    bne ui_cache_edges
um_ui_cache_show:
    ldx #$91
    lda #6
    bne ui_cache_edges
um_layer_display_cached:
    ldx #$91
    lda #7
ui_cache_edges:
    sta menu_cache_owner
    stx menu_cache_command
    lda #0
    sta ui_cache_part
ui_cache_strip:
    ldx ui_cache_part
    lda ui_cache_x,x
    sta menu_cache_x
    lda ui_cache_y,x
    sta menu_cache_y
    lda ui_cache_end,x
    sta menu_cache_end
    lda ui_cache_width,x
    sta menu_cache_width
    jsr menu_region_rows
    inc ui_cache_part
    lda ui_cache_part
    cmp #4
    bne ui_cache_strip
    rts
ui_cache_x: .byte 0,0,0,137
ui_cache_y: .byte 0,182,14,14
ui_cache_end: .byte 14,200,182,182
ui_cache_width: .byte 160,160,2,23


um_verify_chrome:
    lda module_length_lo+1
    ora module_length_hi+1
    beq um_chrome_bad
    lda module_length_hi+1
    cmp #7
    bcc um_chrome_size_ok
    bne um_chrome_bad
    lda module_length_lo+1
    bne um_chrome_bad
um_chrome_size_ok:
    lda #0
    sta um_source_page
    sta um_sum1
    sta um_sum2
    jsr um_refill
    lda module_length_lo+1
    sta um_verify_left
    lda module_length_hi+1
    sta um_verify_left+1
um_verify_byte:
    jsr um_stream_byte
    clc
    adc um_sum1
    sta um_sum1
    clc
    adc um_sum2
    sta um_sum2
    lda um_verify_left
    bne um_verify_low
    dec um_verify_left+1
um_verify_low:
    dec um_verify_left
    lda um_verify_left
    ora um_verify_left+1
    bne um_verify_byte
    lda um_sum1
    cmp module_checksum1+1
    bne um_chrome_bad
    lda um_sum2
    cmp module_checksum2+1
    bne um_chrome_bad
    clc
    rts
um_chrome_bad:
    lda #3
    sta module_error
    sec
    rts
um_sum1: .byte 0
um_sum2: .byte 0
um_verify_left: .word 0
um_toggle_ui:
    jsr ui_close_menu
    lda ui_visible
    beq toggle_ui_flip
    jsr um_ui_cache_save
toggle_ui_flip:
    lda ui_visible
    eor #1
    sta ui_visible
    lda #0
    sta stroke
    sta preview_active
    sta preview_mode
    sta rotation_mode
    lda ui_visible
    bne toggle_ui_show
    jsr um_layer_display_cached
    rts
toggle_ui_show:
    jsr um_ui_cache_show
    jmp render_status
um_status_presets:
    lda tool
    cmp #1
    beq ui_preset_is_custom
    lda ui_custom_selected
    bne ui_preset_is_custom
    lda ui_builtin_shape
    beq ui_preset_is_square
    cmp #1
    beq ui_preset_is_round
    clc
    adc #6
    bne ui_preset_index
ui_preset_is_square:
    lda pen_radius
    clc
    adc #4
    bne ui_preset_index
ui_preset_is_round:
    lda pen_radius
    jmp ui_preset_index
ui_preset_is_custom:
    lda #11
ui_preset_index:
    sta ui_selected_preset
    lda #0
    sta status_index
ui_preset_marker:
    lda status_index
    and #3
    sta temp
    asl a
    asl a
    clc
    adc temp
    clc
    adc #144
    sta ui_byte_x
    lda #1
    sta ui_width
    lda #5
    sta ui_height
    lda status_index
    lsr a
    lsr a
    sta temp
    asl a
    asl a
    asl a
    sec
    sbc temp
    clc
    adc #14
    tax
    lda status_index
    cmp ui_selected_preset
    beq ui_preset_green
    lda #$11
    bne ui_preset_paint
ui_preset_green:
    lda #$33
ui_preset_paint:
    jsr ui_box
    inc status_index
    lda status_index
    cmp #12
    bne ui_preset_marker
    rts


um_end:
