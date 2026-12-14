prefs_reu:
    lda #9
    bne prefs_open
prefs_help:
    lda #10
    bne prefs_open
prefs_help_next:
    lda #11
    bne prefs_open
prefs_speed:
    lda #12
    bne prefs_open
ui_about_window:
    lda #13
prefs_open:
    sta ui_menu
    jsr brush_preview_hide
    jmp ui_menu_render
joy_slow:
    lda #1
    bne joy_set
joy_medium:
    lda #2
    bne joy_set
joy_fast:
    lda #4
joy_set:
    sta joy_step
    jsr joy_caption_update
    jmp render_status
joy_toggle:
    lda joy_step
    cmp #1
    beq joy_fast
    bne joy_slow
joy_step: .byte 1

; Pool ownership is established at boot; never reset it during a live session.
prefs_rescan:
    jmp prefs_reu

; Show hexadecimal capacity and history; the units are written in the window.
prefs_values:
    lda ui_menu
    cmp #9
    beq prefs_value_rows
    rts
prefs_value_rows:
    lda #124
    sta ui_text_x
    lda #22
    sta ui_text_y
    lda reu_present
    jsr prefs_hex_byte
    lda reu_total_slots
    sta prefs_number
    lda reu_total_slots+1
    sta prefs_number+1
    ldx #5
prefs_kb_shift:
    asl prefs_number
    rol prefs_number+1
    dex
    bne prefs_kb_shift
    lda #30
    sta ui_text_y
    jsr prefs_number_text
    lda #38
    sta ui_text_y
    lda capacity
    sta prefs_number
    lda capacity+1
    sta prefs_number+1
    jsr prefs_number_text
    lda #46
    sta ui_text_y
    lda undo_count
    sta prefs_number
    lda undo_count+1
    sta prefs_number+1
prefs_number_text:
    lda prefs_number
    sta math_a
    lda prefs_number+1
    sta math_a+1
    lda #10
    sta math_b
    lda #0
    sta math_b+1
    ldy #4
prefs_decimal:
    jsr math_div
    lda $d030
    clc
    adc #48
    sta prefs_digits,y
    lda math_result
    sta math_a
    lda math_result+1
    sta math_a+1
    dey
    bpl prefs_decimal
    lda #124
    sta ui_text_x
    lda #<prefs_digits
    sta ui_str
    lda #>prefs_digits
    sta ui_str+1
    jmp ui_text
prefs_digits: .byte 48,48,48,48,48,0
prefs_hex_byte:
    pha
    lsr a
    lsr a
    lsr a
    lsr a
    jsr prefs_hex_digit
    pla
    and #15
prefs_hex_digit:
    tax
    lda prefs_hex_chars,x
    sta prefs_digit
    lda #<prefs_digit
    sta ui_str
    lda #>prefs_digit
    sta ui_str+1
    jmp ui_text
prefs_return:
    rts
prefs_number: .word 0
shade_caption: .text "SHADE"
.byte 0
pal_slot: .byte 0
pal_reg: .byte 0
pal_value: .byte 0
pal_index: .byte 0
pal_held: .byte 1

cycle_ready: .byte 0
cycle_phase: .byte 0
cycle_clock_count: .byte 0
cycle_size: .byte 16
cycle_low: .byte 0
cycle_high: .byte 15
cycle_dest: .byte 0
cycle_src: .byte 0
cycle_channel: .byte 0

gradient_min: .word 0
gradient_max: .word 0
gradient_low: .byte 0
gradient_count: .byte 0
gradient_position: .word 0
gradient_saved_ink: .byte 0
gradient_x: .word 0
gradient_row: .byte 0
fb_gradient_vector: .word 0

gradient_threshold_lo: .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
gradient_threshold_hi: .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0



range_defaults: .byte 0,0,0,0,0,15,6,0,0,15,6,0,0,15,6,0,0,15,6,0
range_reset:
    ldx #19
range_reset_byte:
    lda range_defaults,x
    sta range_config,x
    dex
    bpl range_reset_byte
    rts
range_offset:
    lda range_index
    asl a
    asl a
    tax
    rts
cycle_toggle:
    jsr cycle_suspend
    lda range_cycle
    eor #1
    sta range_cycle
    rts

pickup_dimensions:
    lda end_x
    sec
    sbc anchor_x
    sta new_width
    lda end_x+1
    sbc anchor_x+1
    bpl pickup_positive
    cmp #255
    bne pickup_bad
    lda new_width
    beq pickup_bad
    eor #255
    clc
    adc #1
    sta new_width
    lda #0
pickup_positive:
    bne pickup_bad
    lda new_width
    cmp #64
    bcs pickup_bad
    inc new_width
    lda end_y
    sec
    sbc anchor_y
    bcs pickup_height
    eor #255
    clc
    adc #1
pickup_height:
    clc
    adc #1
    sta new_height
    jmp validate_brush_size
pickup_bad:
    sec
    rts

prefs_old_undo:
    lda #0
    sta $d035
    sta $d036
    sta $d039
    sta ptr
    lda #$7d
    sta $d03a
    lda #1
    sta $d03f
    lda #$40
    sta ptr+1
    ldy #0
prefs_copy_undo:
    lda $d03b
    sta (ptr),y
    iny
    bne prefs_copy_undo
    inc ptr+1
    lda ptr+1
    cmp #$bd
    bne prefs_copy_undo
    lda #0
    sta $d03f
    rts
; Give a live warning before an invalid pickup can appear to succeed.
pickup_check:
    lda tool
    cmp #2
    bne pickup_done
    jsr pickup_dimensions
    bcc pickup_valid
    lda #1
    sta pickup_invalid
    lda #<pickup_limit_text
    sta ui_notice
    lda #>pickup_limit_text
    sta ui_notice+1
    jmp render_status
pickup_valid:
    lda #0
    sta pickup_invalid
    sta ui_notice
    sta ui_notice+1
    jmp render_status
pickup_done:
    rts

curve_cached:
    lda #0
    sta curve_cache_index
curve_cached_next:
    ldx curve_cache_index
    lda $c800,x
    sta target_x
    lda $c820,x
    sta target_x+1
    lda $c840,x
    sta target_y
    jsr line
    inc curve_cache_index
    lda curve_cache_index
    cmp #32
    bne curve_cached_next
    rts
; Shift-Z pins a brush bounding box. Drag its lower-right corner and release
; to commit a clockwise quarter turn; right button cancels the interaction.
rotate_arm:
    lda #1
    sta tool
    jsr brush_preview_show
    lda #1
    sta rotation_mode
    jsr rotate_region
    lda brush_region_x
    asl a
    sta anchor_x
    lda #0
    rol a
    sta anchor_x+1
    lda brush_region_y
    sta anchor_y
    lda brush_region_x
    clc
    adc brush_region_width
    asl a
    sta end_x
    lda #0
    rol a
    sta end_x+1
    lda end_x
    bne rotate_end_low
    dec end_x+1
rotate_end_low:
    dec end_x
    lda brush_region_y
    clc
    adc brush_region_height
    sec
    sbc #1
    sta end_y
    lda #1
    sta preview_mode
    jsr draw_outline_shape
    lda #0
    sta preview_mode
    jmp render_status
rotate_dispatch:
    lda rotation_mode
    beq rotate_pass
    lda buttons
    and #2
    bne rotate_cancel
    lda rotation_mode
    cmp #2
    beq rotate_dragging
    jsr inside
    bcs rotate_on_canvas
    jmp rotate_ui_release
rotate_on_canvas:
    lda buttons
    beq rotate_consumed
    lda pointer_x
    eor end_x
    and #252
    bne rotate_consumed
    lda pointer_x+1
    cmp end_x+1
    bne rotate_consumed
    lda pointer_y
    eor end_y
    and #252
    bne rotate_consumed
    inc rotation_mode
    bne rotate_consumed
rotate_dragging:
    lda buttons
    bne rotate_consumed
    jsr rotate_cancel
    jsr rotate_brush
rotate_consumed:
    sec
    rts
rotate_cancel:
    lda #1
    sta input_lock
    lda #0
    sta rotation_mode
    jsr brush_preview_hide
    sec
    rts
rotate_pass:
    clc
    rts
rotation_mode: .byte 0
pickup_invalid: .byte 0
flood_uniform:
    lda #$7f
    sta $dc00
    lda $dc01
    and #$80
    pha
    lda #$40
    sta $dc00
    pla
    bne uniform_allowed
    clc
    rts
uniform_allowed:
    jmp flood_uniform_scan
; Keep the outline outside the brush, and inside the restorable VRAM region.
rotate_region:
    lda brush_region_x
    cmp #3
    bcc rotate_no_left
    dec brush_region_x
    inc brush_region_width
rotate_no_left:
    lda brush_region_x
    clc
    adc brush_region_width
    cmp #137
    bcs rotate_no_right
    inc brush_region_width
rotate_no_right:
    lda brush_region_y
    cmp #15
    bcc rotate_no_top
    dec brush_region_y
    inc brush_region_height
rotate_no_top:
    jmp rotate_region_bottom
prefs_text_tail:
