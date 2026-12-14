; Resident brush and RGB/YUV services. Requester code loads at $cb00.
cache_get:
    sty cache_y
    tya
    lsr a
    tay
    lda (cache_ptr),y
    ldy cache_y
    pha
    tya
    and #1
    bne cache_low
    pla
    lsr a
    lsr a
    lsr a
    lsr a
    rts
cache_low:
    pla
    and #15
    rts
cache_put:
    sta cache_value
    sty cache_y
    tya
    lsr a
    tay
    bcs cache_put_low
    lda cache_value
    asl a
    asl a
    asl a
    asl a
    ora brush_key
    bcc cache_store
cache_put_low:
    lda (cache_ptr),y
    and #$f0
    ora cache_value
cache_store:
    sta (cache_ptr),y
    ldy cache_y
    rts
cache_y: .byte 0
cache_value: .byte 0

; Worker VRAM remains unpacked with stride 64, independent of CPU packing.
worker_vram_row:
    sta cache_value
    lda worker_row
    lsr a
    lsr a
    clc
    adc cache_value
    sta $d03a
    lda worker_row
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta $d039
    rts
; Modal editor owns only the common $c800 workspace. Artwork/history stay put.
pal_read:
    ldy pal_reg
    lda cycle_ready
    bne pal_read_shadow
    lda pal_rgb_present
    bne pal_read_hardware
pal_read_shadow:
    lda pal_rgb_shadow,y
    rts
pal_read_hardware:
    jsr pal_port
    lda $d03b
    and #63
    sta pal_rgb_shadow,y
    pha
    lda #0
    sta $d03f
    pla
    rts
pal_write:
    ldy pal_reg
    lda pal_value
    sta pal_rgb_shadow,y
    lda pal_rgb_present
    beq pal_rgb_done
    jsr pal_port
    lda pal_value
    sta $d03b
    lda #0
    sta $d03f
    rts
pal_file_read:
    lda palette_index
    sta pal_reg
    jmp pal_read
pal_file_write:
    sta pal_value
    lda palette_index
    sta pal_reg
    jmp pal_write
pal_rgb_init:
    lda pal_rgb_ready
    bne pal_rgb_done
    inc pal_rgb_ready
    lda #$40
    jsr pal_overlay_read
    and #63
    sta pal_original
    eor #1
    sta pal_trial
    jsr pal_overlay_write
    lda #$40
    jsr pal_overlay_read
    cmp pal_trial
    php
    lda pal_original
    jsr pal_overlay_write
    lda #0
    sta pal_rgb_present
    plp
    bne pal_rgb_done
    inc pal_rgb_present
pal_rgb_done:
    rts
pal_rgb_ready: .byte 0
pal_rgb_present: .byte 1
pal_port:
    lda #0
    sta $d035
    sta $d03a
    lda #$20
    sta $d03f
    lda pal_reg
    clc
    adc #$40
    sta $d039
    rts
pal_yuv_backup:
    jsr pal_yuv_probe
    ldx #47
pal_yuv_save_byte:
    txa
    clc
    adc #$a0
    jsr pal_overlay_read
    sta $c8b0,x
    dex
    bpl pal_yuv_save_byte
    rts
pal_yuv_restore:
    lda pal_yuv_on
    beq pal_yuv_done
    ldx #47
pal_yuv_restore_byte:
    txa
    clc
    adc #$a0
    sta pal_address
    lda $c8b0,x
    jsr pal_overlay_write
    dex
    bpl pal_yuv_restore_byte
pal_yuv_done:
    rts
; The KERNAL requester temporarily needs black/white on YUV outputs too.
pal_disk_contrast:
    lda pal_yuv_on
    beq pal_yuv_done
    ldx #5
pal_disk_ink:
    lda pal_disk_addresses,x
    sta pal_address
    lda #0
    cpx #1
    bne pal_disk_not_white
    lda #63
pal_disk_not_white:
    cpx #0
    bne pal_disk_store
    lda pal_black
pal_disk_store:
    jsr pal_overlay_write
    dex
    bpl pal_disk_ink
    rts
pal_disk_addresses: .byte $a0,$a1,$b0,$b1,$c0,$c1
pal_yuv_probe:
    lda #0
    sta pal_yuv_on
    lda #$af
    jsr pal_overlay_read
    sta pal_original
    eor #1
    sta pal_trial
    lda #$af
    sta pal_address
    lda pal_trial
    jsr pal_overlay_write
    lda #$af
    jsr pal_overlay_read
    cmp pal_trial
    php
    lda pal_original
    jsr pal_overlay_write
    plp
    bne pal_yuv_done
    inc pal_yuv_on
    lda #$80
    jsr pal_overlay_read
    and #63
    cmp #8
    bcc pal_black_default
    cmp #48
    bcc pal_black_set
pal_black_default:
    lda #25
pal_black_set:
    sta pal_black
    rts
pal_overlay_read:
    sta pal_address
    jsr pal_overlay_port
    lda $d03b
    pha
    lda #0
    sta $d03f
    pla
    rts
pal_overlay_write:
    pha
    jsr pal_overlay_port
    pla
    sta $d03b
    lda #0
    sta $d03f
    rts
pal_overlay_port:
    lda #0
    sta $d035
    sta $d03a
    lda #$20
    sta $d03f
    lda pal_address
    sta $d039
    rts
palette_apply_finish:
    lda palette_restore
    beq pal_far_50
    jmp pal_yuv_restore
pal_far_50:
palette_yuv_all:
    jsr pal_yuv_probe
    lda #0
    sta pal_slot
pal_yuv_all_loop:
    jsr pal_yuv_slot
    inc pal_slot
    lda pal_slot
    cmp #16
    bcc pal_yuv_all_loop
    rts
pal_yuv_slot:
    lda pal_yuv_on
    bne pc_needed
    rts
pc_needed:
    lda #0
    sta pc_action
    ldy #$18
    lda #$90
    jsr reu_workspace
    lda #2
    jsr module_load
    bcs pc_restore
    jsr $cb00
pc_restore:
    ldy #$18
    lda #$91
    jsr reu_workspace
    rts
pal_address: .byte 0
pal_yuv_on: .byte 0
pal_original: .byte 0
pal_trial: .byte 0
pal_black: .byte 25
pal_angle: .byte 0
pal_phase: .byte 0
pal_amplitude: .byte 0
pal_luma: .byte 0
pal_odd: .byte 1
pal_magnitude: .byte 0
palette_end:
.include "src/palette-ranges.inc"



pc_action: .byte 0
pal_mul8:
    sta math_a
    sty math_b
    lda #0
    sta math_a+1
    sta math_b+1
    jmp math_mul

.include "src/gradient-runtime.inc"
.include "src/gradient-conics.inc"

shade_toggle:
    lda shade_mode
    eor #1
    sta shade_mode
    lda #0
    sta gradient_mode
    jmp render_status

ui_fill_solid:
    lda #0
    sta gradient_mode
    sta shade_mode
    rts
ui_fill_gradient:
    jmp palette_editor

gradient_degenerate:
    lda tool
    pha
    lda #5
    sta tool
    jsr draw_filled_rect
    pla
    sta tool
    rts
