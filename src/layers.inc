; Four-layer document services. CPU canvas = active pixels, VRAM $0600 mask.
; Composite and project staging never include UI or floating feedback.
layer_init:
    lda #0
    sta layer_erase
    sta layer_locked
    lda #2
    jsr reu_object_address
    jsr layer_mask_address
    lda #$91
    jsr layer_mask_dma
    jmp layer_dirty_all
layer_flush_active:
    lda #$90
    jsr project_canvas_dma
    lda layer_active
    clc
    adc #2
    jsr reu_object_address
    jsr layer_mask_address
    lda #$90
    jmp layer_mask_dma
layer_fetch_active:
    lda #$91
    jsr project_canvas_dma
    lda layer_active
    clc
    adc #2
    jsr reu_object_address
    jsr layer_mask_address
    lda #$91
    jsr layer_mask_dma
    jmp layer_dirty_all
layer_mask_address:
    lda #0
    sta $df04
    lda $df05
    clc
    adc #$7d
    sta $df05
    lda $df06
    adc #0
    sta $df06
    rts
; Stream exactly 8000 bytes between the VRAM mask and the current REU address.
; REU advances its address across successive 40-byte transfers.
layer_mask_dma:
    sta layer_dma_command
    lda $df04
    sta layer_dma_address
    lda $df05
    sta layer_dma_address+1
    lda $df06
    sta layer_dma_address+2
    lda #0
    sta $d03f
    sta $d035
    sta $d036
    sta $d039
    lda #6
    sta $d03a
    lda #1
    sta $d03f
    lda #200
    sta layer_rows
layer_mask_row:
    lda layer_dma_command
    cmp #$91
    beq layer_mask_read
    ldx #0
layer_mask_capture:
    lda $d03b
    sta layer_mask_buffer,x
    inx
    cpx #40
    bne layer_mask_capture
layer_mask_read:
    lda layer_dma_address
    sta $df04
    lda layer_dma_address+1
    sta $df05
    lda layer_dma_address+2
    sta $df06
    lda #<layer_mask_buffer
    sta $df02
    lda #>layer_mask_buffer
    sta $df03
    lda #40
    sta $df07
    lda #0
    sta $df08
    sta $df09
    sta $df0a
    lda layer_dma_command
    sta $df01
    cmp #$90
    beq layer_mask_next
    ldx #0
layer_mask_emit:
    lda layer_mask_buffer,x
    sta $d03b
    inx
    cpx #40
    bne layer_mask_emit
layer_mask_next:
    lda layer_dma_address
    clc
    adc #40
    sta layer_dma_address
    bcc layer_mask_no_carry
    inc layer_dma_address+1
    bne layer_mask_no_carry
    inc layer_dma_address+2
layer_mask_no_carry:
    dec layer_rows
    bne layer_mask_row
    lda #0
    sta $d03f
    rts
; Plot coverage. Preserve caller's pointers, ink and packed result.
layer_cover_pixel:
    pha
    txa
    pha
    tya
    pha
    jsr layer_pixel_mask_address
    lda layer_erase
    beq layer_cover_set
    lda layer_mask_bit
    eor #255
    and $d03b
    jmp layer_cover_store
layer_cover_set:
    lda layer_mask_bit
    ora $d03b
layer_cover_store:
    sta $d03b
    lda px+1
    lsr a
    lda px
    ror a
    jsr layer_dirty_column
    lda py
    jsr layer_dirty_row
    pla
    tay
    pla
    tax
    pla
    rts
layer_dirty_row:
    cmp layer_dirty_top
    bcs layer_dirty_bottom_check
    sta layer_dirty_top
layer_dirty_bottom_check:
    cmp layer_dirty_bottom
    bcc layer_dirty_done
    sta layer_dirty_bottom
layer_dirty_done:
    rts
layer_dirty_all:
    lda #159
    sta layer_dirty_right
    lda #0
    sta layer_dirty_left
    lda #0
    sta layer_dirty_top
    lda #199
    sta layer_dirty_bottom
    rts
layer_compose:
    lda layer_dirty_top
    cmp #200
    bcc layer_compose_start
    rts
layer_compose_start:
    ldy #$28
    lda #$90
    jsr reu_workspace
    lda #4
    jsr module_load
    bcs layer_compose_abort
    jsr $cb00
layer_compose_abort:
    ldy #$28
    lda #$91
    jsr reu_workspace
    jmp module_report_error
; Fetch a clean composite byte. Input addr=packed offset, result A.
layer_composite_byte:
    lda #7
    jsr reu_object_address
    lda addr
    sta $df04
    lda $df05
    clc
    adc addr+1
    sta $df05
    lda $df06
    adc #0
    sta $df06
    lda #<layer_value
    sta $df02
    lda #>layer_value
    sta $df03
    lda #1
    sta $df07
    lda #0
    sta $df08
    sta $df09
    sta $df0a
    lda #$91
    sta $df01
    lda layer_value
    rts
layer_can_paint:
    ldx layer_active
    lda ui_bit_masks,x
    and layer_locked
    bne layer_paint_denied
    lda ui_bit_masks,x
    and layer_visible
    beq layer_paint_denied
    clc
    rts
layer_paint_denied:
    sec
    rts
layer_erase: .byte 0
layer_locked: .byte 0
layer_backdrop: .byte 0
layer_order: .byte 0,1,2,3
layer_names: .text "LAYER 1 LAYER 2 LAYER 3 LAYER 4 "
layer_dirty_top: .byte 200
layer_dirty_bottom: .byte 0
layer_dma_command: .byte 0
layer_rows: .byte 0
layer_mask_ptr: .word 0
layer_mask_x: .word 0
layer_mask_bit: .byte 0
layer_value: .byte 0
layer_mask_bits: .byte 128,64,32,16,8,4,2,1
layer_mask_buffer:
.incbin "build/zero40.bin"
layer_core_end:

layer_refresh:
    lda layer_dirty_top
    cmp #200
    bcc layer_refresh_dirty
    rts
layer_refresh_dirty:
    jmp layer_compose
layer_cover_span:
    lda fill_byte_x
    jsr layer_dirty_column
    lda fill_byte_x
    clc
    adc fill_count
    sec
    sbc #1
    jsr layer_dirty_column
    lda fill_row
    jsr layer_dirty_row
    tax
    lda row_hi,x
    sta layer_mask_ptr+1
    lda row_lo,x
    lsr layer_mask_ptr+1
    ror a
    lsr layer_mask_ptr+1
    ror a
    sta layer_mask_ptr
    lda fill_left+1
    lsr a
    lda fill_left
    ror a
    lsr a
    lsr a
    sta layer_span_x
    lda fill_right+1
    lsr a
    lda fill_right
    ror a
    lsr a
    lsr a
    sta layer_span_end
    lda #0
    sta $d03f
    sta $d035
    sta $d036
    lda layer_mask_ptr
    clc
    adc layer_span_x
    sta $d039
    lda layer_mask_ptr+1
    adc #6
    sta $d03a
    lda fill_left
    and #7
    tax
    lda layer_left_masks,x
    sta layer_span_bits
layer_span_byte:
    lda layer_span_x
    cmp layer_span_end
    bne layer_span_write
    lda fill_right
    and #7
    tax
    lda layer_right_masks,x
    and layer_span_bits
    sta layer_span_bits
layer_span_write:
    lda layer_erase
    beq layer_span_opaque
    lda layer_span_bits
    eor #255
    and $d03b
    jmp layer_span_store
layer_span_opaque:
    lda layer_span_bits
    ora $d03b
layer_span_store:
    sta $d03b
    lda layer_span_x
    cmp layer_span_end
    beq layer_span_done
    inc layer_span_x
    inc $d039
    bne layer_span_next
    inc $d03a
layer_span_next:
    lda #255
    sta layer_span_bits
    jmp layer_span_byte
layer_span_done:
    rts
layer_dma_address: .byte 0,0,0
layer_span_x: .byte 0
layer_span_end: .byte 0
layer_span_bits: .byte 0
layer_left_masks: .byte 255,127,63,31,15,7,3,1
layer_right_masks: .byte 128,192,224,240,248,252,254,255
; REU-to-REU copy in 1000-byte blocks through a guarded modal workspace.
; Explicit addresses also make the transfer independent of REU autoload state.
layer_copy:
    lda #$91
    ldx #0
    jsr layer_copy_dma
    lda #$90
    ldx #3
    jsr layer_copy_dma
    ldx #0
    jsr layer_copy_step
    ldx #3
    jsr layer_copy_step
    lda layer_copy_count
    bne layer_copy_low
    dec layer_copy_count+1
layer_copy_low:
    dec layer_copy_count
    lda layer_copy_count
    ora layer_copy_count+1
    bne layer_copy
    rts
layer_copy_step:
    lda layer_copy_addresses,x
    clc
    adc #$e8
    sta layer_copy_addresses,x
    lda layer_copy_addresses+1,x
    adc #3
    sta layer_copy_addresses+1,x
    bcc layer_copy_step_done
    inc layer_copy_addresses+2,x
layer_copy_step_done:
    rts
layer_copy_dma:
    pha
    lda layer_copy_addresses,x
    sta $df04
    lda layer_copy_addresses+1,x
    sta $df05
    lda layer_copy_addresses+2,x
    sta $df06
    lda #0
    sta $df02
    sta $df09
    sta $df0a
    lda #$c8
    sta $df03
    lda #$e8
    sta $df07
    lda #3
    sta $df08
    pla
    sta $df01
    rts
layer_history_store:
    lda #$90
    bne layer_history
layer_history_restore:
    lda #$91
layer_history:
    sta layer_history_command
    ldy #$30
    lda #$90
    jsr reu_workspace
    ; The eight-byte undo header never overlaps image/coverage data.
    lda #0
    sta $df04
    sta $df09
    sta $df0a
    lda #$fa
    sta $df05
    lda slot
    sta $df06
    lda #<layer_undo_meta
    sta $df02
    lda #>layer_undo_meta
    sta $df03
    lda #8
    sta $df07
    lda #0
    sta $df08
    lda layer_history_command
    cmp #$91
    beq layer_history_meta_read
    lda layer_active
    sta layer_undo_meta
    lda layer_visible
    sta layer_undo_meta+1
    lda layer_locked
    sta layer_undo_meta+2
    lda layer_backdrop
    sta layer_undo_meta+3
    ldx #3
layer_meta_capture:
    lda layer_order,x
    sta layer_undo_meta+4,x
    dex
    bpl layer_meta_capture
layer_history_meta_read:
    lda layer_history_command
    sta $df01
    cmp #$90
    beq layer_history_pixels
    lda layer_undo_meta
    sta layer_active
    lda layer_undo_meta+1
    sta layer_visible
    lda layer_undo_meta+2
    sta layer_locked
    lda layer_undo_meta+3
    sta layer_backdrop
    ldx #3
layer_meta_restore:
    lda layer_undo_meta+4,x
    sta layer_order,x
    dex
    bpl layer_meta_restore
layer_history_pixels:
    lda layer_active
    clc
    adc #2
    jsr reu_object_address
    lda #0
    sta layer_copy_addresses
    lda $df05
    sta layer_copy_addresses+1
    lda $df06
    sta layer_copy_addresses+2
    lda #0
    sta layer_copy_addresses+3
    sta layer_copy_addresses+4
    lda slot
    sta layer_copy_addresses+5
    lda #32
    sta layer_copy_count
    lda #0
    sta layer_copy_count+1
    jsr layer_history_copy
    lda #0
    sta layer_history_index
    lda #$40
    sta layer_history_offset
    lda #$9c
    sta layer_history_offset+1
layer_history_masks:
    lda layer_history_index
    clc
    adc #2
    jsr reu_object_address
    jsr layer_mask_address
    lda $df04
    sta layer_copy_addresses
    lda $df05
    sta layer_copy_addresses+1
    lda $df06
    sta layer_copy_addresses+2
    lda layer_history_index
    cmp layer_active
    beq layer_history_active_mask
    lda layer_history_offset
    sta layer_copy_addresses+3
    lda layer_history_offset+1
    sta layer_copy_addresses+4
    lda layer_history_offset
    clc
    adc #$40
    sta layer_history_offset
    lda layer_history_offset+1
    adc #$1f
    sta layer_history_offset+1
    jmp layer_history_mask_ready
layer_history_active_mask:
    lda #0
    sta layer_copy_addresses+3
    lda #$7d
    sta layer_copy_addresses+4
layer_history_mask_ready:
    lda slot
    sta layer_copy_addresses+5
    lda #8
    sta layer_copy_count
    lda #0
    sta layer_copy_count+1
    jsr layer_history_copy
    inc layer_history_index
    lda layer_history_index
    cmp #4
    bne layer_history_masks
    ldy #$30
    lda #$91
    jmp reu_workspace
layer_history_copy:
    lda layer_history_command
    cmp #$90
    beq layer_history_copy_ready
    ldx #2
layer_history_swap:
    lda layer_copy_addresses,x
    pha
    lda layer_copy_addresses+3,x
    sta layer_copy_addresses,x
    pla
    sta layer_copy_addresses+3,x
    dex
    bpl layer_history_swap
layer_history_copy_ready:
    jmp layer_copy
layer_copy_addresses: .byte 0,0,0,0,0,0
layer_copy_count: .word 0
layer_history_command: .byte 0
layer_history_index: .byte 0
layer_history_offset: .word 0
layer_undo_meta: .byte 0,1,0,0,0,1,2,3

layer_composite_reu: .byte 0

layer_pixel_mask_address:
    lda #0
    sta $d03f
    sta $d035
    sta $d036
    ldx py
    lda row_hi,x
    sta layer_mask_ptr+1
    lda row_lo,x
    lsr layer_mask_ptr+1
    ror a
    lsr layer_mask_ptr+1
    ror a
    sta layer_mask_ptr
    lda px+1
    sta layer_mask_x+1
    lda px
    lsr layer_mask_x+1
    ror a
    lsr a
    lsr a
    clc
    adc layer_mask_ptr
    sta $d039
    lda layer_mask_ptr+1
    adc #6
    sta $d03a
    lda px
    and #7
    tax
    lda layer_mask_bits,x
    sta layer_mask_bit
    rts
layer_read_visible:
    jsr read_pixel
    lda ptr
    sta addr
    lda ptr+1
    sec
    sbc #$40
    sta addr+1
    jsr layer_composite_byte
    pha
    lda px
    and #1
    bne layer_visible_odd
    pla
    lsr a
    lsr a
    lsr a
    lsr a
    rts
layer_visible_odd:
    pla
    and #15
    rts
layer_read_pickup:
    lda layer_pickup_visible
    bne layer_read_visible
    jsr read_pixel
    sta layer_value
    jsr layer_pixel_mask_address
    lda $d03b
    and layer_mask_bit
    bne layer_pickup_covered
    lda background
    rts
layer_pickup_covered:
    lda layer_value
    rts
layer_clear:
    jsr layer_can_paint
    bcc layer_clear_allowed
    rts
layer_clear_allowed:
    jsr snapshot
    lda #0
    sta $d039
    sta $d03c
    sta $d036
    lda #6
    sta $d03a
    lda #15
    sta $d03f
    lda #$40
    sta $d035
    lda #$1f
    sta $d036
    lda #4
    sta $d03b
layer_clear_wait:
    lda $d035
    ora $d036
    bne layer_clear_wait
    lda #0
    sta $d03f
    sta stroke
    jmp upload
layer_pickup_visible: .byte 0

layer_active: .byte 0
layer_visible: .byte 1

flood_fill:
    jsr layer_can_paint
    bcc flood_layer_allowed
    rts
flood_layer_allowed:
    jmp flood_fill_ready

; Retain the hardware brush path when the active layer is the only visible one.
; Multiple visible layers use the CPU path so readback cannot flatten them.
layer_fast_stamp_allowed:
    jsr layer_can_paint
    bcs layer_fast_no
    lda layer_erase
    bne layer_fast_no
    ldx layer_active
    lda ui_bit_masks,x
    cmp layer_visible
    bne layer_fast_no
    clc
    rts
layer_fast_no:
    sec
    rts
; Build coverage eight pixels at a time after an opaque/matte hardware stamp.
layer_cover_brush:
    lda stamp_x+1
    lsr a
    lda stamp_x
    ror a
    jsr layer_dirty_column
    clc
    adc brush_region_width
    sec
    sbc #1
    jsr layer_dirty_column
    lda #0
    sta brush_row
layer_cover_brush_row:
    jsr brush_cache_row
    lda stamp_x
    sta px
    and #7
    tax
    lda layer_mask_bits,x
    sta layer_brush_bit
    lda stamp_x+1
    sta px+1
    lda stamp_y
    clc
    adc brush_row
    sta py
    jsr layer_dirty_row
    jsr layer_pixel_mask_address
    lda #0
    sta brush_col
    sta layer_brush_bits
layer_cover_brush_pixel:
    lda brush_mode
    cmp #2
    beq layer_cover_brush_opaque
    ldy brush_col
    jsr cache_get
    cmp brush_key
    beq layer_cover_brush_next
layer_cover_brush_opaque:
    lda layer_brush_bits
    ora layer_brush_bit
    sta layer_brush_bits
layer_cover_brush_next:
    lsr layer_brush_bit
    bne layer_cover_brush_count
    jsr layer_cover_brush_flush
    inc $d039
    bne layer_cover_brush_advance
    inc $d03a
layer_cover_brush_advance:
    lda #128
    sta layer_brush_bit
layer_cover_brush_count:
    inc brush_col
    lda brush_col
    cmp brush_width
    bne layer_cover_brush_pixel
    jsr layer_cover_brush_flush
    inc brush_row
    lda brush_row
    cmp brush_height
    bne layer_cover_brush_row
    rts
layer_cover_brush_flush:
    lda layer_brush_bits
    beq layer_brush_flush_done
    ora $d03b
    sta $d03b
    lda #0
    sta layer_brush_bits
layer_brush_flush_done:
    rts
layer_brush_bit: .byte 0
layer_brush_bits: .byte 0

layer_dirty_column:
    cmp layer_dirty_left
    bcs layer_dirty_right_check
    sta layer_dirty_left
layer_dirty_right_check:
    cmp layer_dirty_right
    bcc layer_dirty_column_done
    sta layer_dirty_right
layer_dirty_column_done:
    rts
layer_dirty_left: .byte 160
layer_dirty_right: .byte 0

; Flood regions are defined by both index and coverage. Transparent holes are
; one class even when erased/hidden pixel bytes retain earlier artwork.
layer_flood_prepare:
    lda #0
    sta layer_flood_opaque_fast
    jsr drawing_ink
    lda pointer_x
    sta px
    sta g_seed_x
    lda pointer_x+1
    sta px+1
    sta g_seed_x+1
    lda pointer_y
    sta py
    sta g_seed_y
    jsr read_pixel
    sta geometry_target
    jsr layer_pixel_mask_address
    lda $d03b
    and layer_mask_bit
    beq layer_flood_transparent
    lda #1
    sta layer_flood_covered
    lda layer_erase
    bne layer_flood_scan
    lda geometry_target
    cmp ink
    beq layer_flood_noop
    bne layer_flood_scan
layer_flood_transparent:
    lda #0
    sta layer_flood_covered
    lda layer_erase
    bne layer_flood_noop
layer_flood_scan:
    lda #0
    sta $d039
    sta $d035
    sta $d036
    lda #6
    sta $d03a
    lda #1
    sta $d03f
    lda #0
    ldx layer_flood_covered
    beq layer_flood_scan_value
    lda #255
layer_flood_scan_value:
    sta layer_flood_mask
    lda #$40
    sta layer_copy_count
    lda #$1f
    sta layer_copy_count+1
layer_flood_mask_scan:
    lda $d03b
    cmp layer_flood_mask
    bne layer_flood_mixed
    lda layer_copy_count
    bne layer_flood_scan_low
    dec layer_copy_count+1
layer_flood_scan_low:
    dec layer_copy_count
    lda layer_copy_count
    ora layer_copy_count+1
    bne layer_flood_mask_scan
    lda #0
    sta $d03f
    lda layer_flood_covered
    beq layer_flood_empty
    lda layer_erase
    bne layer_flood_opaque_ready
    lda #1
    sta layer_flood_opaque_fast
layer_flood_opaque_ready:
    jmp flood_uniform
layer_flood_empty:
    jmp uniform_execute
layer_flood_mixed:
    lda #0
    sta $d03f
    clc
    rts
layer_flood_noop:
    sec
    rts
layer_flood_match:
    lda f_x
    sta px
    lda f_x+1
    sta px+1
    lda f_y
    sta py
    lda #$35
    sta $01
    jsr layer_pixel_mask_address
    lda $d03b
    and layer_mask_bit
    beq layer_flood_match_clear
    lda layer_flood_covered
    beq layer_flood_mismatch
    jsr read_pixel
    cmp geometry_target
    bne layer_flood_mismatch
    beq layer_flood_equal
layer_flood_match_clear:
    lda layer_flood_covered
    bne layer_flood_mismatch
layer_flood_equal:
    sec
    bcs layer_flood_return
layer_flood_mismatch:
    clc
layer_flood_return:
    lda #$34
    sta $01
    rts
layer_flood_covered: .byte 0
layer_flood_mask: .byte 0

layer_status:
    lda layer_active
    clc
    adc #49
    sta layer_caption+1
    ldx layer_active
    lda ui_bit_masks,x
    and layer_visible
    beq layer_status_hidden
    lda #86
    bne layer_status_visibility
layer_status_hidden:
    lda #45
layer_status_visibility:
    sta layer_caption+3
    lda ui_bit_masks,x
    and layer_locked
    beq layer_status_unlocked
    lda #75
    bne layer_status_lock
layer_status_unlocked:
    lda #45
layer_status_lock:
    sta layer_caption+4
    lda layer_erase
    beq layer_status_paint
    lda #69
    bne layer_status_erase
layer_status_paint:
    lda #45
layer_status_erase:
    sta layer_caption+5
    lda #<layer_caption
    sta ui_str
    lda #>layer_caption
    sta ui_str+1
    lda #111
    sta ui_text_x
    jmp ui_status_text
layer_caption: .text "L1 V--"
.byte 0

; Clean-composite restoration uses bounded row chunks, never one DMA per byte.
layer_restore_row:
    lda #7
    jsr reu_object_address
    lda work_ptr
    sta layer_restore_address
    lda work_ptr+1
    sec
    sbc #$40
    clc
    adc $df05
    sta layer_restore_address+1
    lda $df06
    adc #0
    sta layer_restore_address+2
    lda brush_region_width
    sta layer_restore_left
    lda #0
    sta $d035
    sta $d036
    lda #1
    sta $d03f
layer_restore_next:
    lda layer_restore_left
    cmp #41
    bcc layer_restore_short
    lda #40
layer_restore_short:
    sta layer_restore_chunk
    sta $df07
    lda #0
    sta $df08
    sta $df09
    sta $df0a
    lda #<layer_mask_buffer
    sta $df02
    lda #>layer_mask_buffer
    sta $df03
    lda layer_restore_address
    sta $df04
    lda layer_restore_address+1
    sta $df05
    lda layer_restore_address+2
    sta $df06
    lda #$91
    sta $df01
    ldx #0
layer_restore_emit:
    lda layer_mask_buffer,x
    sta $d03b
    inx
    cpx layer_restore_chunk
    bne layer_restore_emit
    lda layer_restore_address
    clc
    adc layer_restore_chunk
    sta layer_restore_address
    bcc layer_restore_address_ready
    inc layer_restore_address+1
    bne layer_restore_address_ready
    inc layer_restore_address+2
layer_restore_address_ready:
    lda layer_restore_left
    sec
    sbc layer_restore_chunk
    sta layer_restore_left
    bne layer_restore_next
    rts
layer_restore_address: .byte 0,0,0
layer_restore_left: .byte 0
layer_restore_chunk: .byte 0
layer_flood_opaque_fast: .byte 0

