; Uniform pages can be filled directly after a byte scan, avoiding a flood
; queue and visited bitmap. Arbitrary enclosed regions retain the scanline fill.
flood_uniform_scan:
    lda geometry_target
    jsr duplicate_nibble
    sta uniform_color
    lda #0
    sta ptr
    lda #$40
    sta ptr+1
    ldy #0
uniform_test:
    lda (ptr),y
    cmp uniform_color
    bne uniform_no
    iny
    bne uniform_test
    inc ptr+1
    lda ptr+1
    cmp #$bd
    bne uniform_test
uniform_execute:
    jsr render_status
    jsr snapshot
    jsr uniform_draw
    lda #1
    sta input_lock
    sec
    rts
uniform_no:
    clc
    rts
uniform_color: .byte 0

pickup_limit_text: .text "LIMIT: 64 PX / 1536 BYTES"
.byte 0

