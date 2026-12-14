; A floating brush exists only in display VRAM. The document is authoritative.
; Its clipped byte rectangle is restored before movement, edits or commands.
brush_preview_hide:
    lda brush_preview_active
    beq brush_preview_hidden
    lda #0
    sta brush_transfer_read
    jsr brush_region_transfer
    lda #0
    sta brush_preview_active
brush_preview_hidden:
    rts

brush_preview_prepare:
    lda brush_preview_active
    beq brush_preview_hidden
    lda rotation_mode
    bne brush_preview_frozen
    lda buttons
    bne brush_preview_hide
    lda tool
    cmp #1
    bne brush_preview_hide
    lda pointer_x
    cmp brush_preview_x
    bne brush_preview_hide
    lda pointer_x+1
    cmp brush_preview_x+1
    bne brush_preview_hide
    lda pointer_y
    cmp brush_preview_y
    bne brush_preview_hide
    rts

brush_preview_frozen:
    rts

brush_preview_show:
    lda worker_busy
    beq brush_preview_idle
    rts
brush_preview_idle:
    lda brush_preview_active
    ora buttons
    ora ui_menu
    bne brush_preview_hidden
    lda tool
    cmp #1
    bne brush_preview_hidden
    lda brush_valid
    beq brush_preview_hidden
    jsr inside
    bcc brush_preview_hidden
    lda pointer_x
    sta px
    sta stamp_x
    sta brush_preview_x
    lda pointer_x+1
    sta px+1
    sta stamp_x+1
    sta brush_preview_x+1
    lda pointer_y
    sta py
    sta brush_preview_y
    jsr brush_position
    jsr brush_region_setup
    bcc brush_preview_paint
    rts
brush_preview_paint:
    lda #1
    sta brush_preview_drawing
    jsr drawing_ink
    jsr stamp_brush
    lda #0
    sta brush_preview_drawing
    lda #1
    sta brush_preview_active
    rts

; Input: stamp_x/y and current brush size, origin already inside the canvas.
; Include partial boundary bytes; both pixels of those bytes are artwork.
brush_region_setup:
    ; End coordinate is nonnegative whenever the hotspot is visible.
    lda stamp_x
    clc
    adc brush_width
    sta math_a
    lda stamp_x+1
    adc #0
    lsr a
    lda math_a
    ror a
    adc #0
    sta brush_region_width
    lda stamp_x+1
    bmi brush_region_left_zero
    lsr a
    lda stamp_x
    ror a
    bpl brush_region_left_store
brush_region_left_zero:
    lda #0
brush_region_left_store:
    sta brush_region_x
    lda #160
    ldx ui_visible
    beq brush_region_right
    lda brush_region_x
    cmp #2
    bcs brush_region_left_ready
    lda #2
    sta brush_region_x
brush_region_left_ready:
    lda #137
brush_region_right:
    cmp brush_region_width
    bcs brush_region_end_x
    sta brush_region_width
brush_region_end_x:
    lda brush_region_width
    sec
    sbc brush_region_x
    beq brush_region_empty
    bcc brush_region_empty
    sta brush_region_width
    lda stamp_y
    clc
    adc brush_height
    sta brush_region_height
    lda stamp_y_hi
    adc #0
    beq brush_region_end_height
    lda #255
    sta brush_region_height
brush_region_end_height:
    lda stamp_y_hi
    bmi brush_region_top_zero
    lda stamp_y
    jmp brush_region_top_store
brush_region_top_zero:
    lda #0
brush_region_top_store:
    sta brush_region_y
    lda #200
    ldx ui_visible
    beq brush_region_bottom
    lda brush_region_y
    cmp #14
    bcs brush_region_top_ready
    lda #14
    sta brush_region_y
brush_region_top_ready:
    lda #182
brush_region_bottom:
    cmp brush_region_height
    bcs brush_region_end_y
    sta brush_region_height
brush_region_end_y:
    lda brush_region_height
    sec
    sbc brush_region_y
    beq brush_region_empty
    bcc brush_region_empty
    sta brush_region_height
    clc
    rts
brush_region_empty:
    sec
    rts

; Packed rows between CPU document and main VRAM. Readback is used only
; AFTER a fully contained hardware stamp. Restore never changes artwork.
brush_region_transfer:
    lda #0
    sta brush_transfer_row
    sta $d035
    sta $d036
    lda #1
    sta $d03f
brush_transfer_next_row:
    lda brush_region_y
    clc
    adc brush_transfer_row
    tax
    lda row_lo,x
    clc
    adc brush_region_x
    sta $d039
    sta work_ptr
    lda row_hi,x
    adc #0
    pha
    clc
    adc canvas_base
    sta $d03a
    pla
    clc
    adc #$40
    sta work_ptr+1
    ldy #0
    lda brush_transfer_read
    bne brush_transfer_from_vram
brush_transfer_to_vram:
    jsr layer_restore_row
    jmp brush_transfer_row_done
brush_transfer_from_vram:
    lda $d03b
    sta (work_ptr),y
    iny
    cpy brush_region_width
    bne brush_transfer_from_vram
brush_transfer_row_done:
    inc brush_transfer_row
    lda brush_transfer_row
    cmp brush_region_height
    bne brush_transfer_next_row
    lda #0
    sta $d03f
    rts

brush_preview_active: .byte 0
brush_preview_drawing: .byte 0
brush_preview_x: .word 0
brush_preview_y: .byte 0
brush_region_x: .byte 0
brush_region_y: .byte 0
brush_region_width: .byte 0
brush_region_height: .byte 0
brush_transfer_row: .byte 0
brush_transfer_read: .byte 0
