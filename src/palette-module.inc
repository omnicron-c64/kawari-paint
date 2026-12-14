palette_module_entry:
    ldx #19
pe_backup_settings:
    lda range_config,x
    sta pe_saved,x
    dex
    bpl pe_backup_settings
    jsr worker_abort_if_busy
    jsr brush_preview_hide
    jsr curve_cancel
    jsr path_cancel
    jsr ui_close_menu
    lda #0
    sta rotation_mode
    sta stroke
    sta curve_cache_valid
    jsr build_file_header
    ldx #47
pal_backup:
    lda $c810,x
    sta $c880,x
    dex
    bpl pal_backup
    jsr pal_yuv_backup
    lda foreground
    sta pal_slot
    lda #1
    sta pal_held
    jsr pal_window
    jsr pal_show
    lda #$1b
    sta $d011
pal_loop:
    jsr frame_wait
    jsr input
    jsr cursor
    lda #$ff
    sta $dc02
    lda #$7f
    sta $dc00
    lda $dc01
    and #$80
    bne pal_far_0
    jmp pal_cancel_key
pal_far_0:
    lda #$fe
    sta $dc00
    lda $dc01
    and #2
    bne pal_far_1
    jmp pal_accept_key
pal_far_1:
    jsr pal_cia_restore
    lda buttons
    beq pal_release
    lda pointer_x+1
    beq pal_loop_skip_112
    jmp pal_loop
pal_loop_skip_112:
    lda pointer_y
    cmp #42
    bcs pal_loop_skip_115
    jmp pal_loop
pal_loop_skip_115:
    cmp #148
    bcc pe_original_controls
    jsr pe_click
    jmp pal_loop
pe_original_controls:
    cmp #55
    bcc pal_pick
    cmp #134
    bcc pal_far_100
    jmp pal_buttons
pal_far_100:
    cmp #70
    bcs pal_loop_skip_121
    jmp pal_loop
pal_loop_skip_121:
    ldx #0
pal_find_slider:
    cmp #70
    bcs pal_slider_row
    jmp pal_loop
pal_slider_row:
    cmp #79
    bcc pal_slider
    sec
    sbc #20
    inx
    cpx #3
    bcc pal_find_slider
    bcc pal_loop_skip_135
    jmp pal_loop
pal_loop_skip_135:
pal_release:
    lda #0
    sta pal_held
    bne pal_loop_skip_139
    jmp pal_loop
pal_loop_skip_139:
pal_pick:
    lda pointer_x
    sec
    sbc #64
    bcs pal_loop_skip_144
    jmp pal_loop
pal_loop_skip_144:
    ldx #0
pal_pick_div:
    cmp #12
    bcc pal_pick_done
    sbc #12
    inx
    cpx #16
    bcc pal_pick_div
    bcc pal_loop_skip_153
    jmp pal_loop
pal_loop_skip_153:
pal_pick_done:
    stx pal_slot
    jsr pal_show
    jmp pal_loop
pal_slider:
    lda pointer_x
    sec
    sbc #96
    bcs pal_far_2
    jmp pal_loop
pal_far_2:
    cmp #128
    bcc pal_far_3
    jmp pal_loop
pal_far_3:
    lsr a
    sta pal_value
    txa
    pha
    lda pal_slot
    asl a
    asl a
    sta pal_reg
    pla
    clc
    adc pal_reg
    sta pal_reg
    jsr pal_write
    jsr pal_yuv_slot
    jsr pal_show
    jmp pal_loop
pal_buttons:
    cmp #146
    bcs pal_loop_jump
    lda pal_held
    bne pal_loop_jump
    lda pointer_x
    cmp #64
    bcc pal_loop_jump
    cmp #124
    bcc pal_accept_key
    cmp #144
    bcc pal_loop_jump
    cmp #236
    bcc pal_cancel_key
pal_loop_jump:
    jmp pal_loop
pal_cancel_key:
    ldx #19
pe_restore_settings:
    lda pe_saved,x
    sta range_config,x
    dex
    bpl pe_restore_settings
    jsr pal_cia_restore
    ldx #47
pal_rollback:
    lda $c880,x
    sta $c810,x
    dex
    bpl pal_rollback
    jsr apply_file_palette
    jsr pal_yuv_restore
pal_accept_key:
    jsr pal_cia_restore
    lda buttons
    sta last_buttons
    lda #1
    sta input_lock
    jmp project_close
pal_cia_restore:
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    rts
pal_window:
    lda #24
    sta ui_byte_x
    lda #112
    sta ui_width
    lda #168
    sta ui_height
    ldx #28
    lda #0
    jsr ui_box
    lda #25
    sta ui_byte_x
    lda #110
    sta ui_width
    lda #166
    sta ui_height
    ldx #29
    lda #$11
    jsr ui_box
    lda #0
    sta ui_text_fg
    lda #1
    sta ui_text_bg
    lda #32
    sta ui_text_x
    lda #32
    sta ui_text_y
    lda #<pal_title
    sta ui_str
    lda #>pal_title
    sta ui_str+1
    jsr ui_text
    lda #32
    sta ui_text_x
    lda #138
    sta ui_text_y
    lda #<pal_commands
    sta ui_str
    lda #>pal_commands
    sta ui_str+1
    jmp ui_text
pal_show:
    lda #0
    sta pal_index
pal_swatch:
    lda pal_index
    asl a
    sta temp
    asl a
    clc
    adc temp
    adc #32
    sta ui_byte_x
    lda #6
    sta ui_width
    lda #10
    sta ui_height
    lda pal_index
    jsr duplicate_nibble
    ldx #43
    jsr ui_box
    inc pal_index
    lda pal_index
    cmp #16
    bcc pal_swatch
    lda pal_slot
    tax
    lda prefs_hex_chars,x
    sta pal_label+3
    lda #83
    sta pal_label
    lda #48
    sta pal_label+2
    lda #32
    sta ui_text_x
    lda #57
    sta ui_text_y
    lda #<pal_label
    sta ui_str
    lda #>pal_label
    sta ui_str+1
    jsr ui_text
    lda #0
    sta pal_index
pal_channel:
    lda pal_slot
    asl a
    asl a
    clc
    adc pal_index
    sta pal_reg
    jsr pal_read
    sta pal_value
    lsr a
    lsr a
    lsr a
    lsr a
    tax
    lda prefs_hex_chars,x
    sta pal_label+2
    lda pal_value
    and #15
    tax
    lda prefs_hex_chars,x
    sta pal_label+3
    ldx pal_index
    lda pal_letters,x
    sta pal_label
    lda pal_rows,x
    sta ui_text_y
    lda #32
    sta ui_text_x
    lda #<pal_label
    sta ui_str
    lda #>pal_label
    sta ui_str+1
    jsr ui_text
    lda #48
    sta ui_byte_x
    lda #64
    sta ui_width
    lda #8
    sta ui_height
    ldx pal_index
    lda pal_rows,x
    clc
    adc #6
    tax
    lda #0
    jsr ui_box
    lda #48
    clc
    adc pal_value
    sta ui_byte_x
    lda #1
    sta ui_width
    lda #8
    sta ui_height
    ldx pal_index
    lda pal_rows,x
    clc
    adc #6
    tax
    lda #$11
    jsr ui_box
    inc pal_index
    lda pal_index
    cmp #3
    bcs pal_channels_done
    jmp pal_channel
pal_channels_done:
    jmp pe_show

pal_title: .text "18-BIT RGB - SELECT A COLOR"
    .byte 0
pal_commands: .text "OK / RETURN         CANCEL / STOP"
    .byte 0
pal_letters: .text "RGB"
pal_rows: .byte 64,84,104
pal_label: .text "R 00"
    .byte 0

.include "src/palette-range-ui.inc"
