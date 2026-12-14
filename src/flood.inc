; Scanline fill: REU uses a VRAM bitmap/ring; no REU uses the pre-fill
; undo image plus a CPU seed ring. Neither path borrows display VRAM.
flood_engine:
    lda #0
    sta f_head
    sta f_head+1
    sta f_tail
    sta f_tail+1
    sta f_count
    sta f_count+1
    sta f_overflow
    sta f_minx
    sta f_minx+1
    sta f_miny
    lda #63
    sta f_maxx
    lda #1
    sta f_maxx+1
    lda #199
    sta f_maxy
f_bounds_ready:
    lda f_minx
    sta f_recovery_x
    lda f_minx+1
    sta f_recovery_x+1
    lda f_miny
    sta f_recovery_y
    lda g_seed_x
    sta f_x
    lda g_seed_x+1
    sta f_x+1
    lda g_seed_y
    sta f_y
    jmp f_process
f_next:
    lda geometry_abort
    bne f_done
    lda f_count
    ora f_count+1
    bne f_dequeue
    lda f_overflow
    beq f_done
    jsr f_recover
    bcs f_process
f_done:
    rts
f_dequeue:
    lda f_head
    sta g_vaddr
    lda f_head+1
    clc
    adc geometry_queue
    sta g_vaddr+1
    jsr geometry_queue_get
    lda g_seed_x
    sta f_x
    lda g_seed_x+1
    sta f_x+1
    lda g_seed_y
    sta f_y
    lda f_count
    bne f_count_low
    dec f_count+1
f_count_low:
    dec f_count
    lda #0
    sta f_index
    jsr f_advance
f_process:
    jsr f_test
    bcc f_next
    lda f_x
    sta f_left
    sta f_right
    lda f_x+1
    sta f_left+1
    sta f_right+1
f_expand_left:
    lda f_x
    bne f_left_low
    dec f_x+1
f_left_low:
    dec f_x
    jsr f_test
    bcc f_expand_right_start
    lda f_x
    sta f_left
    lda f_x+1
    sta f_left+1
    jmp f_expand_left
f_expand_right_start:
    lda f_right
    sta f_x
    lda f_right+1
    sta f_x+1
f_expand_right:
    inc f_x
    bne f_right_low
    inc f_x+1
f_right_low:
    jsr f_test
    bcc f_span
    lda f_x
    sta f_right
    lda f_x+1
    sta f_right+1
    jmp f_expand_right
f_span:
    lda f_left
    sta fill_left
    lda f_left+1
    sta fill_left+1
    lda f_right
    sta fill_right
    lda f_right+1
    sta fill_right+1
    lda f_y
    sta fill_row
    sta fill_bottom
    sta f_saved_y
    jsr geometry_span
    jsr f_mark
    lda f_saved_y
    sec
    sbc #1
    sta f_y
    jsr f_scan_neighbor
    lda f_saved_y
    clc
    adc #1
    sta f_y
    jsr f_scan_neighbor
    jsr geometry_poll
    jmp f_next
; Only queue the first pixel of each target-colored run on the adjacent row.
f_scan_neighbor:
    lda #0
    sta f_inrun
    lda f_left
    sta f_x
    lda f_left+1
    sta f_x+1
f_neighbor_loop:
    jsr f_test
    bcc f_neighbor_gap
    lda f_inrun
    bne f_neighbor_step
    jsr f_enqueue
    lda #1
    sta f_inrun
    bne f_neighbor_step
f_neighbor_gap:
    lda #0
    sta f_inrun
f_neighbor_step:
    lda f_x
    cmp f_right
    bne f_neighbor_more
    lda f_x+1
    cmp f_right+1
    beq f_neighbor_done
f_neighbor_more:
    inc f_x
    bne f_neighbor_loop
    inc f_x+1
    jmp f_neighbor_loop
f_neighbor_done:
    rts
f_enqueue:
    lda f_count
    sec
    sbc flood_queue_limit
    lda f_count+1
    sbc flood_queue_limit+1
    bcs f_ring_full
    lda geometry_snapshot
    beq f_vram_capacity
    lda f_count+1
    cmp #1
    bcs f_ring_full
f_vram_capacity:
    lda f_count+1
    cmp #8
    bcs f_ring_full
    lda f_tail
    sta g_vaddr
    lda f_tail+1
    clc
    adc geometry_queue
    sta g_vaddr+1
    lda f_x
    sta g_seed_x
    lda f_x+1
    sta g_seed_x+1
    lda f_y
    sta g_seed_y
    jsr geometry_queue_put
    inc f_count
    bne f_count_ready
    inc f_count+1
f_count_ready:
    lda #2
    sta f_index
    jmp f_advance
f_ring_full:
    lda #1
    sta f_overflow
    rts
; f_head/f_tail are in the same page. Indexed updates wrap at 8192 bytes.
f_advance:
    ldx f_index
    lda f_head,x
    clc
    adc #4
    sta f_head,x
    bcc f_advance_done
    inc f_head+1,x
    lda geometry_snapshot
    beq f_vram_wrap
    lda f_head+1,x
    and #3
    jmp f_wrap_store
f_vram_wrap:
    lda f_head+1,x
    and #31
f_wrap_store:
    sta f_head+1,x
f_advance_done:
    rts
; Bounds and target test read the canonical document, never the UI.
f_test:
    lda f_y
    cmp f_miny
    bcc f_not_target
    cmp f_maxy
    bcc f_test_x
    bne f_not_target
f_test_x:
    lda f_x
    sec
    sbc f_minx
    lda f_x+1
    sbc f_minx+1
    bcc f_not_target
    lda f_maxx
    sec
    sbc f_x
    lda f_maxx+1
    sbc f_x+1
    bcc f_not_target
    lda layer_flood_opaque_fast
    beq f_test_coverage
    ldy f_y
    lda f_x+1
    lsr a
    lda f_x
    ror a
    clc
    adc row_lo,y
    sta ptr
    lda row_hi,y
    adc #$40
    sta ptr+1
    ldy #0
    lda f_x
    and #1
    beq f_test_even
    lda (ptr),y
    and #15
    jmp f_test_color
f_test_even:
    lda (ptr),y
    lsr a
    lsr a
    lsr a
    lsr a
f_test_color:
    cmp geometry_target
    bne f_not_target
    sec
    rts
f_test_coverage:
    jsr layer_flood_match
    rts
f_not_target:
    clc
    rts
; Address of the bitmap byte containing f_x,f_y.
f_bitaddr:
    ldx f_y
    lda row_lo,x
    sta g_vaddr
    lda row_hi,x
    sta g_vaddr+1
    lsr g_vaddr+1
    ror g_vaddr
    lsr g_vaddr+1
    ror g_vaddr
    lda f_x+1
    lsr a
    lda f_x
    ror a
    lsr a
    lsr a
    clc
    adc g_vaddr
    sta g_vaddr
    lda g_vaddr+1
    adc geometry_bitmap
    sta g_vaddr+1
    rts
f_mark:
    lda geometry_snapshot
    beq f_mark_bitmap
    rts
f_mark_bitmap:
    lda f_saved_y
    sta f_y
    lda f_left
    sta f_x
    lda f_left+1
    sta f_x+1
    jsr f_bitaddr
    lda f_right+1
    lsr a
    lda f_right
    ror a
    lsr a
    lsr a
    sta f_lastbyte
    lda f_left+1
    lsr a
    lda f_left
    ror a
    lsr a
    lsr a
    sta f_byte
    lda f_left
    and #7
    tax
    lda f_first_masks,x
f_mark_byte:
    sta g_mask
    lda f_byte
    cmp f_lastbyte
    bne f_mark_write
    lda f_right
    and #7
    tax
    lda f_last_masks,x
    and g_mask
    sta g_mask
f_mark_write:
    jsr geometry_or
    lda f_byte
    cmp f_lastbyte
    beq f_mark_done
    inc f_byte
    inc g_vaddr
    bne f_mark_addr
    inc g_vaddr+1
f_mark_addr:
    lda #255
    bne f_mark_byte
f_mark_done:
    rts
; Overflow fallback finds target pixels adjoining this operation's visited set.
; Pre-existing destination-colored pixels cannot make disconnected regions fill.
f_recover:
    lda #0
    sta f_wrapped
    lda f_recovery_y
    sta f_y
    lda f_recovery_x
    sta f_x
    lda f_recovery_x+1
    sta f_x+1
    jmp f_recover_pixel
f_recover_row:
    lda f_minx
    sta f_x
    lda f_minx+1
    sta f_x+1
f_recover_pixel:
    jsr f_test
    bcc f_recover_step
    lda f_x
    sta f_probe_x
    lda f_x+1
    sta f_probe_x+1
    lda f_y
    sta f_probe_y
    dec f_y
    jsr f_visited
    bne f_found
    inc f_y
    inc f_y
    jsr f_visited
    bne f_found
    dec f_y
    lda f_x
    bne f_probe_left
    dec f_x+1
f_probe_left:
    dec f_x
    jsr f_visited
    bne f_found
    inc f_x
    bne f_probe_center
    inc f_x+1
f_probe_center:
    inc f_x
    bne f_probe_right
    inc f_x+1
f_probe_right:
    jsr f_visited
    bne f_found
    jsr f_restore_probe
f_recover_step:
    lda f_x
    cmp f_maxx
    bne f_recover_more
    lda f_x+1
    cmp f_maxx+1
    bne f_recover_more
    jsr geometry_poll
    lda geometry_abort
    bne f_recover_done
    lda f_y
    cmp f_maxy
    beq f_recover_wrap
    inc f_y
    jmp f_recover_row
f_recover_more:
    inc f_x
    bne f_recover_pixel
    inc f_x+1
    jmp f_recover_pixel
f_recover_wrap:
    lda f_wrapped
    bne f_recover_done
    inc f_wrapped
    lda f_miny
    sta f_y
    jmp f_recover_row
f_recover_done:
    clc
    rts
f_found:
    jsr f_restore_probe
    lda f_x
    sta f_recovery_x
    lda f_x+1
    sta f_recovery_x+1
    lda f_y
    sta f_recovery_y
    sec
    rts
f_restore_probe:
    lda f_probe_x
    sta f_x
    lda f_probe_x+1
    sta f_x+1
    lda f_probe_y
    sta f_y
    rts
f_visited:
    lda f_y
    cmp #200
    bcs f_visit_none
    lda f_x+1
    cmp #1
    bcc f_visit_valid
    bne f_visit_none
    lda f_x
    cmp #64
    bcs f_visit_none
f_visit_valid:
    lda geometry_snapshot
    bne f_visited_snapshot
    jsr f_bitaddr
    jsr geometry_peek
    lda f_x
    and #7
    tax
    lda f_bits,x
    and g_read
    rts
f_visit_none:
    lda #0
    rts
f_first_masks = layer_left_masks
f_last_masks = layer_right_masks
f_bits = layer_mask_bits
f_head: .word 0
f_tail: .word 0
f_count: .word 0
f_index: .byte 0
f_x: .word 0
f_y: .byte 0
f_left: .word 0
f_right: .word 0
f_saved_y: .byte 0
f_inrun: .byte 0
f_overflow: .byte 0
f_byte: .byte 0
f_lastbyte: .byte 0
f_minx: .word 0
f_maxx: .word 319
f_miny: .byte 0
f_maxy: .byte 199
f_probe_x: .word 0
f_probe_y: .byte 0
f_recovery_x: .word 0
f_recovery_y: .byte 0
f_wrapped: .byte 0

; The unchanged pre-fill undo image identifies original target pixels.
; This distinguishes new paint from pre-existing destination-colored islands.
f_visited_snapshot:
    lda f_x
    sta px
    lda f_x+1
    sta px+1
    lda f_y
    sta py
    jsr read_pixel
    cmp ink
    bne f_snapshot_none
    ldx f_y
    lda f_x+1
    lsr a
    lda f_x
    ror a
    clc
    adc row_lo,x
    sta g_vaddr
    lda row_hi,x
    adc #$7d
    sta g_vaddr+1
    jsr geometry_peek
    lda f_x
    and #1
    bne f_snapshot_odd
    lda g_read
    lsr a
    lsr a
    lsr a
    lsr a
    jmp f_snapshot_color
f_snapshot_odd:
    lda g_read
    and #15
f_snapshot_color:
    cmp geometry_target
    bne f_snapshot_none
    lda #1
    rts
f_snapshot_none:
    lda #0
    rts
