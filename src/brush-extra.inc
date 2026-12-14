bt_extra:
    lda brush_command
    cmp #2
    beq bt_store
    cmp #3
    beq bt_restore
    cmp #4
    beq bt_validate_jump
    cmp #5
    bne pr_wide_auto_50
    jmp bt_palette_capture
pr_wide_auto_50:
    cmp #6
    bne pr_wide_auto_52
    jmp bt_palette_load
pr_wide_auto_52:
    cmp #7
    bne pr_wide_auto_54
    jmp bt_palette_save
pr_wide_auto_54:
    sec
    rts
bt_validate_jump:
    jmp bt_validate
bt_store:
    lda brush_valid
    beq bt_nothing
    lda brush_width
    sta $ca00
    lda brush_height
    sta $ca01
    lda brush_stride
    sta $ca02
    lda brush_key
    sta $ca03
    lda brush_handle
    sta $ca04
    lda brush_palette_valid
    sta $ca05
    lda #$91
    jsr bt_palette_temp
    lda #$90
    jsr bt_spare_pixels
    lda #$90
    jsr bt_spare_header
    lda #1
    sta spare_valid
    clc
    rts
bt_restore:
    lda spare_valid
    beq bt_nothing
    lda #$91
    jsr bt_spare_header
    lda $ca00
    sta brush_width
    lda $ca01
    sta brush_height
    lda $ca02
    sta brush_stride
    lda $ca03
    sta brush_key
    lda $ca04
    sta brush_handle
    lda $ca05
    sta brush_palette_valid
    lda #$90
    jsr bt_palette_temp
    lda #$91
    jsr bt_spare_pixels
    lda #1
    sta brush_valid
    lda #0
    sta brush_error
    clc
    rts
bt_nothing:
    sec
    rts
bt_spare_pixels:
    pha
    lda #0
    sta rk_cpu
    sta rk_offset
    sta rk_length
    lda #$e0
    sta rk_cpu+1
    sta rk_offset+1
    lda #8
    sta rk_length+1
    pla
    jmp reu_dma
bt_spare_header:
    pha
    lda #0
    sta rk_cpu
    sta rk_offset
    sta rk_length
    lda #$ca
    sta rk_cpu+1
    lda #$e8
    sta rk_offset+1
    lda #1
    sta rk_length+1
    pla
    jmp reu_dma

; RGB provenance belongs to the brush; loading never alters artwork colors.
bt_palette_capture:
    jsr build_file_header
bt_palette_load:
    lda #$90
    jsr bt_palette_file
    lda #1
    sta brush_palette_valid
    clc
    rts
bt_palette_save:
    lda #$91
    jsr bt_palette_staged
    clc
    rts
bt_palette_staged:
    pha
    lda #0
    sta rk_cpu
    lda #$48
    sta rk_cpu+1
    jmp bt_palette_common
bt_palette_file:
    pha
    lda #$10
    sta rk_cpu
    lda #$c8
    sta rk_cpu+1
    jmp bt_palette_common
bt_palette_temp:
    pha
    lda #$10
    sta rk_cpu
    lda #$ca
    sta rk_cpu+1
bt_palette_common:
    lda #0
    sta rk_offset
    sta rk_length+1
    lda #$e9
    sta rk_offset+1
    lda #48
    sta rk_length
    pla
    jmp reu_dma
