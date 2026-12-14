fb_panel:
    lda #11
    jsr duplicate_nibble
    lda #2
    sta ui_byte_x
    lda #135
    sta ui_width
    lda #168
    sta ui_height
    lda #$bb
    ldx #14
    jsr ui_box
    jmp fb_controls
fb_controls:
    lda fb_scale
    clc
    adc #48
    sta fb_caption_scale
    lda #15
    sta ui_text_fg
    lda #11
    sta ui_text_bg
    lda #175
    sta ui_text_y
    lda #3
    sta ui_text_x
    lda #<fb_control_text
    sta ui_str
    lda #>fb_control_text
    sta ui_str+1
    jsr ui_text
    lda #3
    sta ui_text_fg
    lda #<fb_four_text
    sta ui_str
    lda #>fb_four_text
    sta ui_str+1
    lda #3
    sta ui_text_x
    lda fb_scale
    cmp #4
    beq fb_controls_zoom
    lda #<fb_eight_text
    sta ui_str
    lda #>fb_eight_text
    sta ui_str+1
    lda #13
    sta ui_text_x
fb_controls_zoom:
    jsr ui_text
    lda fb_grid
    beq fb_controls_layers
    lda #23
    sta ui_text_x
    lda #<fb_grid_text
    sta ui_str
    lda #>fb_grid_text
    sta ui_str+1
    jsr ui_text
fb_controls_layers:
    lda layer_active
    clc
    adc #49
    sta fb_layer_digit
    lda layer_active
    asl a
    sta fb_control_temp
    asl a
    clc
    adc fb_control_temp
    asl a
    clc
    adc #79
    sta ui_text_x
    lda #<fb_layer_digit
    sta ui_str
    lda #>fb_layer_digit
    sta ui_str+1
    jsr ui_text
    lda #<fb_caption
    sta ui_notice
    lda #>fb_caption
    sta ui_notice+1
    jmp render_status
fb_render_start:
    lda #0
    sta fb_view_ready
    jsr fb_limit
    jsr fb_reference
    jsr fb_prepare_source
    lda fb_coprocessor
    beq fb_render_fallback
    jsr fb_install_worker
    lda #1
    sta fb_busy
    lda #120
    sta fb_deadline
    rts
fb_render_fallback:
    lda #1
    sta fb_fallback
    jsr fb_cpu_expand
    jmp fb_render_complete
fb_reference:
    lda #0
    sta fb_row
fb_reference_row:
    lda fb_ref_x
    sta fb_read_x
    lda #0
    sta fb_read_x+1
    lda fb_row
    clc
    adc fb_ref_y
    sta fb_read_y
    lda #64
    sta fb_length
    jsr fb_read_composite
    lda fb_row
    clc
    adc #18
    tax
    lda row_lo,x
    clc
    adc #2
    sta $d039
    lda row_hi,x
    adc canvas_base
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
    ldx #0
fb_reference_emit:
    lda $4100,x
    sta $d03b
    inx
    cpx #64
    bne fb_reference_emit
    inc fb_row
    lda fb_row
    cmp #152
    bne fb_reference_row
    lda #0
    sta $d03f
    rts
fb_prepare_source:
    lda #0
    sta fb_row
    sta fb_vram_ptr
    lda #$26
    sta fb_vram_ptr+1
fb_prepare_row:
    lda fb_origin_x
    sta fb_read_x
    and #1
    sta fb_nibble
    lda fb_origin_x+1
    sta fb_read_x+1
    lda fb_row
    clc
    adc fb_origin_y
    sta fb_read_y
    lda fb_source_width
    lsr a
    clc
    adc fb_nibble
    sta fb_length
    jsr fb_read_composite
    jsr fb_port_ptr
    ldx #0
    lda #0
    sta fb_col
fb_prepare_pixel:
    lda $4100,x
    ldy fb_nibble
    bne fb_prepare_low
    lsr a
    lsr a
    lsr a
    lsr a
    bne fb_prepare_emit
    beq fb_prepare_emit
fb_prepare_low:
    and #15
    inx
fb_prepare_emit:
    sta $d03b
    lda fb_nibble
    eor #1
    sta fb_nibble
    inc fb_col
    lda fb_col
    cmp fb_source_width
    bne fb_prepare_pixel
    lda fb_vram_ptr
    clc
    adc fb_source_width
    sta fb_vram_ptr
    bcc fb_prepare_next
    inc fb_vram_ptr+1
fb_prepare_next:
    inc fb_row
    lda fb_row
    cmp fb_source_height
    bne fb_prepare_row
    lda #0
    sta $d03f
    rts
fb_port_ptr:
    lda #0
    sta $d035
    sta $d036
    lda fb_vram_ptr
    sta $d039
    lda fb_vram_ptr+1
    sta $d03a
    lda #1
    sta $d03f
    rts
fb_install_worker:
    jsr worker_stop
    lda #0
    sta $d035
    sta $d036
    sta $d039
    lda #2
    sta $d03a
    lda #1
    sta $d03f
    lda #<fb_zoom_worker_image
    sta work_ptr
    lda #>fb_zoom_worker_image
    sta work_ptr+1
    lda #<fb_zoom_worker_end-fb_zoom_worker_image
    sta fb_remaining
    lda #>fb_zoom_worker_end-fb_zoom_worker_image
    sta fb_remaining+1
    ldy #0
fb_install_byte:
    lda (work_ptr),y
    sta $d03b
    inc work_ptr
    bne fb_install_count
    inc work_ptr+1
fb_install_count:
    lda fb_remaining
    bne fb_install_low
    dec fb_remaining+1
fb_install_low:
    dec fb_remaining
    lda fb_remaining
    ora fb_remaining+1
    bne fb_install_byte
    inc fb_header+3
    lda #1
    sta fb_header+4
    lda fb_scale
    sta fb_header+5
    lda fb_source_width
    sta fb_header+6
    lda fb_source_height
    sta fb_header+7
    lda fb_grid
    sta fb_header+8
    lda #0
    sta fb_header+12
    sta fb_header+13
    sta fb_header+14
    sta $d039
    lda #5
    sta $d03a
    ldx #0
fb_send_header:
    lda fb_header,x
    sta $d03b
    inx
    cpx #16
    bne fb_send_header
    lda #0
    ldy #$20
    jsr worker_register
    lda #2
    ldy #$21
    jsr worker_register
    lda #0
    ldy #$2b
    jsr worker_register
    lda #0
    jmp worker_control
fb_worker_poll:
    lda fb_busy
    bne fb_worker_active
    rts
fb_worker_active:
    dec fb_deadline
    beq fb_worker_failed
    lda #0
    sta $d035
    sta $d036
    sta $d039
    lda #5
    sta $d03a
    lda #1
    sta $d03f
    ldx #0
fb_read_reply:
    lda $d03b
    sta fb_reply,x
    inx
    cpx #16
    bne fb_read_reply
    lda #0
    sta $d03f
    lda fb_reply+4
    cmp #4
    beq fb_worker_failed
    cmp #3
    bne fb_worker_return
    lda fb_reply+12
    bne fb_worker_failed
    lda fb_reply+13
    cmp fb_header+3
    bne fb_worker_failed
    lda fb_reply+14
    cmp #152
    bne fb_worker_failed
    ldx #0
fb_check_reply:
    cpx #4
    beq fb_check_reply_next
    cpx #12
    bcs fb_check_reply_next
    lda fb_reply,x
    cmp fb_header,x
    bne fb_worker_failed
fb_check_reply_next:
    inx
    cpx #16
    bne fb_check_reply
    jsr worker_stop
    lda #0
    sta fb_busy
    jmp fb_render_complete
fb_worker_return:
    rts
fb_worker_failed:
    jsr worker_stop
    lda #0
    sta fb_busy
    lda #1
    sta fb_fallback
    jsr fb_prepare_source
    jsr fb_cpu_expand
fb_render_complete:
    ; Copy the prepared 128x152 pane with the native 2-D blitter.
    lda #15
    sta $d03f
    lda #0
    sta $d02f
    sta $d031
    lda #128
    sta $d030
    lda #152
    sta $d032
    lda #$2c
    sta $d035
    lda #0
    sta $d036
    sta $d039
    sta $d03a
    sta $d03c
    lda #64
    sta $d03d
    lda #32
    sta $d03b
    lda #0
    sta $d02f
    sta $d036
    sta $d03a
    lda canvas_base
    sta $d035
    lda #140
    sta $d039
    lda #18
    sta $d03c
    lda #160
    sta $d03d
    jsr fb_blit_execute
    bcs fb_render_copy_failed
    lda #1
    sta fb_view_ready
    jsr fb_locator
    jmp fb_controls
fb_render_copy_failed:
    rts
; Cores without the optional CPU use the same bounded source/pane layout.
fb_cpu_expand:
    lda #0
    sta fb_out_y
    sta fb_vram_ptr
    lda #$2c
    sta fb_vram_ptr+1
fb_cpu_row:
    lda fb_out_y
    lsr a
    lsr a
    ldx fb_scale
    cpx #8
    bne fb_cpu_source_y
    lsr a
fb_cpu_source_y:
    sta math_a
    lda #0
    sta math_a+1
    sta math_b+1
    lda fb_source_width
    sta math_b
    jsr math_mul
    lda math_result
    sta $d039
    lda math_result+1
    clc
    adc #$26
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
    ldx #0
fb_cpu_read_source:
    lda $d03b
    sta $4200,x
    inx
    cpx fb_source_width
    bne fb_cpu_read_source
    jsr fb_port_ptr
    lda #0
    sta fb_col
fb_cpu_pixel:
    ldx fb_col
    lda $4200,x
    jsr duplicate_nibble
    sta fb_fill
    lda fb_out_y
    clc
    adc #1
    ldx fb_scale
    dex
    stx fb_repeat
    and fb_repeat
    bne fb_cpu_ink
    lda fb_grid
    beq fb_cpu_ink
    lda #$bb
    sta fb_fill
fb_cpu_ink:
    lda fb_scale
    lsr a
    sta fb_repeat
fb_cpu_repeat:
    lda fb_fill
    dec fb_repeat
    bne fb_cpu_write
    ldx fb_grid
    beq fb_cpu_write
    and #$f0
    ora #11
fb_cpu_write:
    sta $d03b
    lda fb_repeat
    bne fb_cpu_repeat
    inc fb_col
    lda fb_col
    cmp fb_source_width
    bne fb_cpu_pixel
    lda fb_vram_ptr
    clc
    adc #64
    sta fb_vram_ptr
    bcc fb_cpu_next
    inc fb_vram_ptr+1
fb_cpu_next:
    inc fb_out_y
    lda fb_out_y
    cmp #152
    beq wide_fatbits_render_7
    jmp fb_cpu_row
wide_fatbits_render_7:
    lda #0
    sta $d03f
    rts
fb_locator:
    lda fb_origin_x
    sec
    sbc fb_ref_x
    clc
    adc #4
    sta fb_locator_left
    clc
    adc fb_source_width
    sec
    sbc #1
    sta fb_locator_right
    lda fb_origin_y
    sec
    sbc fb_ref_y
    clc
    adc #18
    sta fb_locator_top
    clc
    adc fb_source_height
    sec
    sbc #1
    sta fb_locator_bottom
    lda fb_locator_left
    sta fb_plot_x
fb_locator_horizontal:
    lda fb_locator_top
    sta fb_plot_y
    jsr fb_plot_overlay
    lda fb_locator_bottom
    sta fb_plot_y
    jsr fb_plot_overlay
    lda fb_plot_x
    cmp fb_locator_right
    beq fb_locator_sides
    inc fb_plot_x
    jmp fb_locator_horizontal
fb_locator_sides:
    lda fb_locator_top
    sta fb_plot_y
fb_locator_vertical:
    lda fb_locator_left
    sta fb_plot_x
    jsr fb_plot_overlay
    lda fb_locator_right
    sta fb_plot_x
    jsr fb_plot_overlay
    lda fb_plot_y
    cmp fb_locator_bottom
    beq fb_locator_done
    inc fb_plot_y
    jmp fb_locator_vertical
fb_locator_done:
    rts
fb_plot_overlay:
    ldx fb_plot_y
    lda fb_plot_x
    lsr a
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
    lda $d03b
    sta fb_plot_pair
    lda fb_plot_x
    and #1
    bne fb_plot_overlay_low
    lda fb_plot_pair
    ora #$f0
    sta $d03b
    rts
fb_plot_overlay_low:
    lda fb_plot_pair
    ora #15
    sta $d03b
    rts
fb_locator_left: .byte 0
fb_locator_right: .byte 0
fb_locator_top: .byte 0
fb_locator_bottom: .byte 0
fb_plot_x: .byte 0
fb_plot_y: .byte 0
fb_plot_pair: .byte 0
fb_control_temp: .byte 0
fb_layer_digit: .byte 49,0
fb_four_text: .text "4X"
.byte 0
fb_eight_text: .text "8X"
.byte 0
fb_grid_text: .text "GRID"
.byte 0
fb_caption: .text "FATBITS "
fb_caption_scale: .text "4X G GRID M EXIT"
.byte 0
fb_control_text: .text "4X   8X   GRID    <    >    ^    V    1     2     3     4"
.byte 0
fb_row: .byte 0
fb_col: .byte 0
fb_nibble: .byte 0
fb_vram_ptr: .word 0
fb_remaining: .word 0
fb_deadline: .byte 0
fb_out_y: .byte 0
fb_fill: .byte 0
fb_repeat: .byte 0
fb_header: .byte $46,$5a,1,0,1,4,32,38,1,0,$26,$2c,0,0,0,0
fb_reply: .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

fb_blit_execute:
    lda #64
    sta $d03b
    ldx #0
    ldy #0
fb_blit_wait:
    lda $d03d
    beq fb_blit_done
    dex
    bne fb_blit_wait
    dey
    bne fb_blit_wait
    lda #0
    sta $d03f
    sta $d035
    sta $d036
    sta fb_view_ready
    lda #<fb_blit_notice
    sta ui_notice
    lda #>fb_blit_notice
    sta ui_notice+1
    jsr render_status
    sec
    rts
fb_blit_done:
    lda #0
    sta $d03f
    sta $d035
    sta $d036
    clc
    rts
fb_blit_notice: .text "ZOOM COPY ERROR - M EXIT"
.byte 0
