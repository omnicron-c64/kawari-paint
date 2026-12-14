; Three-color pointer: enhanced sprite 0, or three hires sprite masks.
; The allocator lends only UNUSED tail bytes of the packed-brush reservation.
; A >1408-byte no-REU brush switches to ordinary layered sprites, preserving
; the full 1536-byte brush budget and the exact 32000-byte undo image.
pointer_init:
    ldx #0
pointer_copy:
    lda pointer_patterns,x
    sta $06c0,x
    inx
    bne pointer_copy
pointer_init_regs:
    lda #$1c
    sta $07f8
    lda #$1d
    sta $07f9
    lda #$1e
    sta $07fa
    lda #1
    sta $d028
    lda #2
    sta $d029
    lda #0
    sta $d035
    sta $d036
    sta $d03a
    lda #$20
    sta $d03f
    lda #$88
    sta $d039
    lda $d03b
    and #2
    sta pointer_cap
    lda #0
    sta $d03f
    lda #255
    sta pointer_stride
    jmp pointer_refresh
pointer_refresh:
    lda worker_busy
    bne pointer_done
    lda brush_stride
    cmp pointer_stride
    bne pointer_changed
    lda brush_height
    cmp pointer_height
    bne pointer_changed
    lda brush_valid
    cmp pointer_valid
    bne pointer_changed
    lda reu_present
    cmp pointer_reu
    bne pointer_changed
pointer_done:
    rts
pointer_changed:
    lda brush_stride
    sta pointer_stride
    lda brush_height
    sta pointer_height
    lda brush_valid
    sta pointer_valid
    lda reu_present
    sta pointer_reu
    lda #0
    sta $d027
    lda #7
    sta $d015
    lda #$1c
    sta $07f8
    lda pointer_cap
    beq pointer_done
    lda #0
    ldy #$e0
    jsr worker_register
    lda #$ff
    sta pointer_page
    lda #$e4
    sta pointer_base
    lda reu_present
    beq pointer_tail
    lda #9
    ldx #$fd
    ldy #1
    jsr vram_claim
    lda #$fd
    sta pointer_page
    lda #$df
    sta pointer_base
    bne pointer_planes
pointer_tail:
    lda brush_valid
    beq pointer_planes
    lda brush_stride
    sta math_a
    lda brush_height
    sta math_b
    lda #0
    sta math_a+1
    sta math_b+1
    jsr math_mul
    lda math_result
    cmp #$81
    lda math_result+1
    sbc #5
    bcc pointer_planes
    rts
pointer_planes:
    lda #0
    sta $d035
    lda pointer_page
    sta $d03a
    lda #0
    ldx reu_present
    bne pointer_address
    lda #$80
pointer_address:
    sta $d039
    lda #1
    sta $d03f
    ldx #0
pointer_plane1:
    lda $0740,x
    ora $0780,x
    sta $d03b
    inx
    cpx #64
    bne pointer_plane1
    lda #0
pointer_plane2:
    sta $d03b
    dex
    bne pointer_plane2
    sta $d03f
    lda #$00
    ldy #$d0
    jsr worker_register
    lda #$21
    ldy #$d1
    jsr worker_register
    lda pointer_base
    ldy #$e8
    jsr worker_register
    lda #1
    ldy #$e1
    jsr worker_register
    lda #1
    ldy #$e0
    jsr worker_register
    lda #$1b
    sta $07f8
    lda #1
    sta $d015
    rts
pointer_cap: .byte 0
pointer_stride: .byte 255
pointer_height: .byte 255
pointer_valid: .byte 255
pointer_reu: .byte 255
pointer_page: .byte 0
pointer_base: .byte 0
