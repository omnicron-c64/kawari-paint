; Loaded at CB00 only while the full C800-CEFF workspace is saved in REU.
.include "build/resident-equates.inc"
.org $cb00
lc_entry:
    lda layer_dirty_top
    sta lc_y
lc_row:
    ldx lc_y
    lda row_lo,x
    sta lc_offset
    lda row_hi,x
    sta lc_offset+1
    lda layer_backdrop
    jsr duplicate_nibble
    ldx #159
lc_blank:
    sta $c800,x
    dex
    cpx #255
    bne lc_blank
    lda #0
    sta lc_order
lc_layer:
    ldx lc_order
    lda layer_order,x
    sta lc_index
    tax
    lda ui_bit_masks,x
    and layer_visible
    bne lc_layer_visible
    jmp lc_next_layer
lc_layer_visible:
    txa
    clc
    adc #2
    jsr reu_object_address
    lda $df05
    sta lc_base+1
    lda $df06
    sta lc_base+2
    lda #0
    sta lc_base
    lda layer_composite_reu
    bne lc_inactive
    lda lc_index
    cmp layer_active
    bne lc_inactive
    lda lc_offset
    sta work_ptr
    lda lc_offset+1
    clc
    adc #$40
    sta work_ptr+1
    ldy #159
lc_active_pixels:
    lda (work_ptr),y
    sta $c8a0,y
    dey
    cpy #255
    bne lc_active_pixels
    lda lc_offset+1
    sta lc_mask_offset+1
    lda lc_offset
    lsr lc_mask_offset+1
    ror a
    lsr lc_mask_offset+1
    ror a
    sta $d039
    lda lc_mask_offset+1
    clc
    adc #6
    sta $d03a
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
    ldx #0
lc_active_mask:
    lda $d03b
    sta $c940,x
    inx
    cpx #40
    bne lc_active_mask
    lda #0
    sta $d03f
    beq lc_blend
lc_inactive:
    lda lc_offset
    sta rk_object_offset
    lda lc_offset+1
    sta rk_object_offset+1
    lda #$a0
    sta rk_cpu
    lda #$c8
    sta rk_cpu+1
    lda #160
    sta rk_length
    lda #0
    sta rk_length+1
    lda lc_index
    clc
    adc #2
    ldx #$91
    jsr reu_object_dma
    lda lc_offset+1
    sta lc_mask_offset+1
    lda lc_offset
    lsr lc_mask_offset+1
    ror a
    lsr lc_mask_offset+1
    ror a
    sta rk_object_offset
    lda lc_mask_offset+1
    clc
    adc #$7d
    sta rk_object_offset+1
    lda #$40
    sta rk_cpu
    lda #$c9
    sta rk_cpu+1
    lda #40
    sta rk_length
    lda lc_index
    clc
    adc #2
    ldx #$91
    jsr reu_object_dma
lc_blend:
    lda layer_dirty_right
    lsr a
    lsr a
    clc
    adc #1
    sta lc_mask_end
    lda layer_dirty_left
    and #$fc
    tax
    lsr a
    lsr a
    tay
lc_mask_byte:
    lda $c940,y
    sta lc_bits
    lda #4
    sta lc_pairs
lc_pair:
    lda #0
    asl lc_bits
    bcc lc_no_left
    lda #$f0
lc_no_left:
    asl lc_bits
    bcc lc_no_right
    ora #15
lc_no_right:
    sta lc_nibbles
    and $c8a0,x
    sta lc_ink
    lda lc_nibbles
    eor #255
    and $c800,x
    ora lc_ink
    sta $c800,x
    inx
    dec lc_pairs
    bne lc_pair
    iny
    cpy lc_mask_end
    bne lc_mask_byte
lc_next_layer:
    inc lc_order
    lda lc_order
    cmp #4
    beq lc_output
    jmp lc_layer
lc_output:
    lda lc_offset
    clc
    adc layer_dirty_left
    sta rk_object_offset
    lda lc_offset+1
    adc #0
    sta rk_object_offset+1
    lda layer_dirty_left
    sta rk_cpu
    lda #0
    sta rk_length+1
    lda #$c8
    sta rk_cpu+1
    lda layer_dirty_right
    sec
    sbc layer_dirty_left
    clc
    adc #1
    sta rk_length
    lda #7
    ldx #$90
    jsr reu_object_dma
    lda fb_active
    bne lc_row_displayed
    lda #0
    sta $d035
    sta $d036
    lda lc_offset
    clc
    adc layer_dirty_left
    sta $d039
    lda lc_offset+1
    adc canvas_base
    sta $d03a
    lda #1
    sta $d03f
    ldx layer_dirty_left
lc_display_byte:
    lda ui_visible
    beq lc_display_visible
    lda lc_y
    cmp #14
    bcc lc_display_skip
    cmp #182
    bcs lc_display_skip
    cpx #2
    bcc lc_display_skip
    cpx #137
    bcs lc_display_skip
lc_display_visible:
    lda $c800,x
    sta $d03b
    jmp lc_display_next
lc_display_skip:
    lda $d03b
lc_display_next:
    cpx layer_dirty_right
    beq lc_row_displayed
    inx
    jmp lc_display_byte
lc_row_displayed:
    lda #0
    sta $d03f
    lda lc_y
    cmp layer_dirty_bottom
    beq lc_done
    inc lc_y
    jmp lc_row
lc_done:
    lda #200
    sta layer_dirty_top
    lda #160
    sta layer_dirty_left
    lda #0
    sta layer_dirty_right
    sta layer_dirty_bottom
    rts
lc_y: .byte 0
lc_order: .byte 0
lc_index: .byte 0
lc_offset: .word 0
lc_base: .byte 0,0,0
lc_mask_offset: .word 0
lc_bits: .byte 0
lc_pairs: .byte 0
lc_nibbles: .byte 0
lc_ink: .byte 0

lc_mask_end: .byte 0
