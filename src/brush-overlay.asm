.include "build/resident-equates.inc"
.org $cb00
bt_entry:
    lda brush_command
    beq bt_capture
    cmp #1
    beq bt_transform_jump
    jmp bt_extra
bt_transform_jump:
    jmp bt_transform
bt_capture:
    jsr worker_abort_if_busy
    jsr brush_preview_hide
    lda anchor_x
    sec
    sbc end_x
    lda anchor_x+1
    sbc end_x+1
    bcs capture_end_left
    lda anchor_x
    sta capture_x
    lda anchor_x+1
    sta capture_x+1
    lda end_x
    sec
    sbc anchor_x
    sta new_width
    lda end_x+1
    sbc anchor_x+1
    jmp capture_width
capture_end_left:
    lda end_x
    sta capture_x
    lda end_x+1
    sta capture_x+1
    lda anchor_x
    sec
    sbc end_x
    sta new_width
    lda anchor_x+1
    sbc end_x+1
capture_width:
    beq capture_width_low
    sec
    rts
capture_width_low:
    lda new_width
    cmp #64
    bcc capture_width_valid
    sec
    rts
capture_width_valid:
    inc new_width
    jmp capture_y
capture_y:
    lda anchor_y
    cmp end_y
    bcs capture_end_top
    sta capture_y0
    lda end_y
    sec
    sbc anchor_y
    jmp capture_height
capture_end_top:
    lda end_y
    sta capture_y0
    lda anchor_y
    sec
    sbc end_y
capture_height:
    cmp #64
    bcc capture_height_valid
    sec
    rts
capture_height_valid:
    clc
    adc #1
    sta new_height
    jsr bt_validate
    bcc capture_capacity_valid
    sec
    rts
capture_capacity_valid:
    ; Keep the last custom brush before replacing it with a new pickup.
    jsr bt_store
    jsr bt_palette_capture
    lda new_width
    sta brush_width
    lda new_height
    sta brush_height
    lda new_stride
    sta brush_stride
    lda #0
    sta brush_error
    lda background
    sta brush_key
    lda #0
    sta brush_row
capture_row:
    jsr brush_cache_row
    lda #0
    sta brush_col
capture_pixel:
    lda capture_x
    clc
    adc brush_col
    sta px
    lda capture_x+1
    adc #0
    sta px+1
    lda capture_y0
    clc
    adc brush_row
    sta py
    jsr layer_read_pickup
    ldy brush_col
    jsr cache_put
    inc brush_col
    lda brush_col
    cmp brush_width
    bne capture_pixel
    inc brush_row
    lda brush_row
    cmp brush_height
    bne capture_row
    lda #1
    sta brush_valid
    clc
    rts
bt_transform:
    lda worker_busy
    beq transform_idle
    rts
transform_idle:
    lda transform_kind
    sta transform_kind
    jsr brush_preview_hide
    lda brush_valid
    beq bt_no_brush
    lda brush_width
    sta new_width
    lda brush_height
    sta new_height
    lda transform_kind
    cmp #3
    bne transform_scale
    lda brush_height
    sta new_width
    lda brush_width
    sta new_height
transform_scale:
    lda transform_kind
    cmp #4
    bne transform_half
    lda brush_width
    asl a
    sta new_width
    lda brush_height
    asl a
    sta new_height
transform_half:
    lda transform_kind
    cmp #5
    bne bt_transform_done
    lda brush_width
    clc
    adc #1
    lsr a
    sta new_width
    lda brush_height
    clc
    adc #1
    lsr a
    sta new_height
bt_transform_done:
    clc
    rts
bt_no_brush:
    sec
    rts

bt_validate:
    lda new_width
    beq brush_size_bad
    cmp #65
    bcs brush_size_bad
    clc
    adc #1
    lsr a
    sta new_stride
    lda new_height
    beq brush_size_bad
    cmp #65
    bcs brush_size_bad
    sta math_b
    lda #0
    sta math_b+1
    sta math_a+1
    lda new_stride
    sta math_a
    jsr math_mul
    lda math_result
    sta brush_bytes
    lda math_result+1
    sta brush_bytes+1
    cmp #6
    bcc brush_size_good
    bne brush_size_bad
    lda brush_bytes
    bne brush_size_bad
brush_size_good:
    clc
    rts
brush_size_bad:
    sec
    rts

.include "src/brush-extra.inc"
bt_end:
