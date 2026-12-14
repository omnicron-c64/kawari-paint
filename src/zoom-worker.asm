; Bounded FatBits row expander. This CPU sees shared VRAM only.
zs = $02
zd = $04
zr = $06
zy = $08
zx = $09
zc = $0a
zn = $0b
zg = $0c
.org $0200
zw_entry:
    sei
    cld
    ldx #$ff
    txs
    lda $0500
    cmp #$46
    bne zw_bad
    lda $0501
    cmp #$5a
    bne zw_bad
    lda $0502
    cmp #1
    bne zw_bad
    lda $0504
    cmp #1
    bne zw_bad
    lda $0505
    cmp #4
    beq zw_four
    cmp #8
    bne zw_bad
    lda $0506
    cmp #16
    bne zw_bad
    lda $0507
    cmp #19
    bne zw_bad
    jmp zw_bounds
zw_four:
    lda $0506
    cmp #32
    bne zw_bad
    lda $0507
    cmp #38
    bne zw_bad
zw_bounds:
    lda $0508
    cmp #2
    bcs zw_bad
    lda $050a
    cmp #$26
    bne zw_bad
    lda $050b
    cmp #$2c
    bne zw_bad
    lda #0
    sta zs
    sta zd
    sta zy
    lda #$26
    sta zs+1
    lda #$2c
    sta zd+1
    lda #2
    sta $0504
    jmp zw_row
zw_bad:
    lda #1
    sta $050c
    lda #4
    beq wide_zoom_worker_0
    jmp zw_finish
wide_zoom_worker_0:
zw_row:
    lda #0
    sta zx
    sta zg
    lda zy
    clc
    adc #1
    ldx $0505
    dex
    stx zn
    and zn
    bne zw_choose_row
    lda $0508
    sta zg
zw_choose_row:
    ; Expand one row per source row, then copy that packed row vertically.
    ; This avoids repeating nibble/scale work for all 152 output scanlines.
    lda zy
    and zn
    bne zw_repeat_row
    lda zd
    sta zr
    lda zd+1
    sta zr+1
    jmp zw_pixel
zw_repeat_row:
    ldy #0
    lda zg
    bne zw_grid_row
zw_copy_row:
    lda (zr),y
    sta (zd),y
    iny
    cpy #64
    bne zw_copy_row
    jmp zw_copied_row
zw_grid_row:
    lda #$bb
zw_grid_byte:
    sta (zd),y
    iny
    cpy #64
    bne zw_grid_byte
zw_copied_row:
    lda zd
    clc
    adc #64
    sta zd
    bcc zw_row_done
    inc zd+1
    jmp zw_row_done
zw_pixel:
    ldy zx
    lda (zs),y
    cmp #16
    bcs zw_bad
    sta zc
    asl a
    asl a
    asl a
    asl a
    ora zc
    sta zc
    lda zg
    beq zw_color_ready
    lda #$bb
    sta zc
zw_color_ready:
    lda $0505
    lsr a
    sta zn
    ldy #0
zw_repeat:
    lda zc
    dec zn
    bne zw_store
    ldx $0508
    beq zw_store
    and #$f0
    ora #11
zw_store:
    sta (zd),y
    inc zd
    bne zw_advance_ready
    inc zd+1
zw_advance_ready:
    lda zn
    bne zw_repeat
    inc zx
    lda zx
    cmp $0506
    bne zw_pixel
zw_row_done:
    inc zy
    lda zy
    sta $050e
    cmp #152
    beq zw_done
    lda $0505
    sec
    sbc #1
    and zy
    beq wide3_zoom_worker_0
    jmp zw_row
wide3_zoom_worker_0:
    lda zs
    clc
    adc $0506
    sta zs
    bcs wide3_zoom_worker_1
    jmp zw_row
wide3_zoom_worker_1:
    inc zs+1
    jmp zw_row
zw_done:
    lda #0
    sta $050c
    lda #3
zw_finish:
    sta $0504
    lda $0503
    sta $050d
zw_park:
    jmp zw_park
zw_end:
