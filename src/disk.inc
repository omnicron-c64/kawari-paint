; Native KWP1 sequential files: 64-byte header, 32000 pixels, CRC16-CCITT.
; KERNAL/editor ZP is a different context from the painter's ZP.
io_ptr = $fb
file_header = $c800
dos_text = $c900
saved_zp = $ce00
session_palette = $c880
; No EEPROM persistence flag is ever enabled.
build_file_header:
    jsr pal_rgb_init
    ldx #15
header_fixed:
    lda native_header,x
    sta file_header,x
    dex
    bpl header_fixed
    lda foreground
    sta file_header+12
    lda background
    sta file_header+13
    lda #0
    sta palette_index
    sta $d035
    sta $d03a
    lda #$20
    sta $d03f
    ldx #16
palette_capture:
    jsr pal_file_read
    sta file_header,x
    inx
    inc palette_index
    lda palette_index
    and #3
    cmp #3
    bne palette_capture_next
    inc palette_index
palette_capture_next:
    cpx #64
    bne palette_capture
    lda #0
    sta $d03f
    rts
apply_file_palette:
    lda #0
    sta palette_restore
    jmp palette_apply_start
restore_session_palette:
    lda #1
    sta palette_restore
palette_apply_start:
    jsr pal_rgb_init
    lda #0
    sta palette_index
    sta $d035
    sta $d03a
    lda #$20
    sta $d03f
    ldx #16
palette_apply:
    lda palette_index
    clc
    adc #$40
    sta $d039
    lda palette_restore
    beq palette_from_file
    lda session_palette-16,x
    jmp palette_write_component
palette_from_file:
    lda file_header,x
palette_write_component:
    jsr pal_file_write
    inx
    inc palette_index
    lda palette_index
    and #3
    cmp #3
    bne palette_apply_next
    inc palette_index
palette_apply_next:
    cpx #64
    bne palette_apply
    lda #0
    sta $d03f
    jmp palette_apply_finish
native_header:
.text "KWP1"
.byte 1,2,64,1,200,0,0,125,1,0,0,0
disk_device: .byte 8
disk_kind: .byte 0
disk_result: .byte 0
disk_dos_code: .byte 0
disk_serial_status: .byte 0
disk_file_open: .byte 0
disk_command_open: .byte 0
disk_commit: .byte 0
disk_eof: .byte 0
header_index: .byte 0
palette_index: .byte 0
palette_restore: .byte 0
dos_length: .byte 0
io_byte: .byte 0
io_crc: .word 0
file_crc: .word 0
name_length: .byte 7
name_buffer: .text "PICTURE"
.byte 0,0,0,0,0
working_name: .text "                    "
name_editing: .byte 0
name_print_index: .byte 0
saved_cia_a: .byte 0
saved_cia_ddr: .byte 0
saved_cia_bddr: .byte 0
saved_cia2_a: .byte 0
saved_cia2_ddr: .byte 0

; The overlay borrows $8000-$bcff. Preserve the CPU canvas first.
fatbits_toggle:
    jsr curve_cancel
    jsr path_cancel
    lda #0
    sta curve_stage
    sta curve_cache_valid
    sta rotation_mode
    sta stroke
    lda #7
    jmp project_open
layers_panel:
    lda #4
    jmp project_open
export_file:
    lda #5
    jmp project_open
export_file_direct:
    lda #6
    jmp project_open
disk_save:
    lda #0
    jmp project_open
disk_load:
    lda #1
    jmp project_open
save_file:
    lda #2
    jmp project_open
load_file:
    lda #3
project_open:
    cmp #10
    bcc project_cold_palette
    cmp #14
    bcs project_open_warm
    pha
    lda #8
    jsr cold_ensure
    pla
    bcc project_open_warm
    rts
project_cold_palette:
    cmp #8
    bne project_open_warm
    pha
    lda #7
    jsr cold_ensure
    pla
    bcc project_open_warm
    rts
project_open_warm:
    sta project_action
    jsr cycle_suspend
    jsr worker_abort_if_busy
    jsr brush_preview_hide
    lda module_active
    beq wide_disk_1
    jmp project_open_failed
wide_disk_1:
    lda #$0b
    sta $d011
    jsr layer_flush_active
    jsr layer_compose
    ldy #$20
    lda #$90
    jsr reu_workspace
    lda #3
    ldx project_action
    cpx #8
    bne project_choose_fatbits
    lda #7
    bne project_choose_module
project_choose_fatbits:
    cpx #7
    bne project_choose_module
    lda #5
project_choose_module:
    jsr module_load
    bcs project_open_abort
    lda module_id
    sta module_active
    lda project_action
    cmp #7
    beq project_open_fatbits
    cmp #8
    beq project_open_fatbits
    jmp project_dispatch
project_open_fatbits:
    jmp $8000
fatbits_close:
    lda #0
    sta fb_active
    sta ui_notice
    sta ui_notice+1
project_close:
    lda #0
    sta layer_composite_reu
    ldy #$20
    lda #$91
    jsr reu_workspace
    jsr layer_fetch_active
    lda #0
    sta module_active
    jmp project_restore_graphics
project_open_abort:
    lda #$91
    jsr project_canvas_dma
    ldy #$20
    lda #$91
    jsr reu_workspace
project_open_failed:
    lda #$1b
    sta $d011
    jmp module_report_error
project_canvas_dma:
    pha
    lda #0
    sta rk_cpu
    sta rk_object_offset
    sta rk_object_offset+1
    sta rk_length
    lda #$40
    sta rk_cpu+1
    lda #$7d
    sta rk_length+1
    pla
    tax
    lda layer_active
    clc
    adc #2
    jmp reu_object_dma
project_action: .byte 0

project_restore_graphics:
    jsr upload
    jsr set_graphics
    jsr pointer_init
    lda #$1b
    sta $d011
    jsr cursor
    jsr mouse_wait
    jmp mouse_baseline

fb_active: .byte 0
fb_scale: .byte 4
fb_grid: .byte 1
fb_origin_x: .word 0
fb_origin_y: .byte 0

fb_initialized: .byte 0

; Valid only while module 5 owns the canvas window.
fb_dot_vector: .word 0
fb_span_vector: .word 0

cold_ensure:
    sta cold_id
    tax
    lda cold_cached-7,x
    bne cold_ready
    lda #9
    jsr project_open
    lda cold_id
    tax
    lda cold_cached-7,x
    beq cold_failed
cold_ready:
    clc
    rts
cold_failed:
    lda #4
    sta module_error
    lda #<cold_missing_text
    sta ui_notice
    lda #>cold_missing_text
    sta ui_notice+1
    jsr render_status
    sec
    rts
