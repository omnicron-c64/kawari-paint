; Only the host accesses Kawari I/O. The auxiliary CPU sees VRAM exclusively.
worker_control:
    ldy #$22
worker_register:
    tax
    lda #0
    sta $d035
    sta $d036
    sta $d03a
    lda #$20
    sta $d03f
    sty $d039
    txa
    sta $d03b
    lda #0
    sta $d03f
    rts
worker_stop:
    lda #1
    jmp worker_control
worker_submit:
    jsr vram_ensure
    jsr worker_stop
    lda #$20
    sta $d03f
    lda $d03b
    pha
    lda #0
    sta $d03f
    pla
    cmp #1
    beq worker_available
    lda transform_kind
    cmp #3
    bne worker_unavailable
    jmp rotate_fallback
worker_unavailable:
    lda #2
    jmp worker_reject
worker_available:
    lda #0
    sta worker_lease
    sta worker_error
    lda reu_present
    bne worker_alloc_input
    lda #1
    sta worker_lease
    lda #0
    sta $d011
    sta $d037
    lda #1
    jsr vram_free
    jsr vram_reserve_worker
    bcc worker_alloc_input
    jmp worker_alloc_failed
worker_alloc_input:
    lda #4
    ldy #16
    jsr vram_alloc
    bcc worker_input_allocated
    jmp worker_alloc_failed
worker_input_allocated:
    sta worker_src_hi
    lda #5
    ldy #16
    jsr vram_alloc
    bcc worker_output_allocated
    jmp worker_alloc_failed
worker_output_allocated:
    sta worker_dst_hi
    lda #1
    sta worker_busy
    lda #120
    sta worker_deadline
    inc worker_seq
    lda worker_seq
    sta worker_header+3
    lda #1
    sta worker_header+4
    lda transform_kind
    sta worker_header+5
    lda brush_width
    sta worker_header+6
    lda brush_height
    sta worker_header+7
    lda new_width
    sta worker_header+8
    lda new_height
    sta worker_header+9
    lda worker_src_hi
    sta worker_header+10
    lda worker_dst_hi
    sta worker_header+11
    lda #0
    sta worker_header+12
    sta worker_header+13
    sta worker_header+14
    lda #$7a
    ldx reu_present
    bne worker_limit_ready
    lda #$7d
worker_limit_ready:
    sta worker_header+15
    lda #0
    sta worker_transfer
    jsr worker_cache_transfer
    ; Install the fixed worker image, while its CPU remains reset.
    lda #<worker_image
    sta work_ptr
    lda #>worker_image
    sta work_ptr+1
    lda #<worker_image_end-worker_image
    sta worker_remaining
    lda #>worker_image_end-worker_image
    sta worker_remaining+1
    lda #0
    sta $d039
    lda #2
    sta $d03a
    lda #1
    sta $d03f
    ldy #0
worker_install:
    lda (work_ptr),y
    sta $d03b
    inc work_ptr
    bne worker_install_count
    inc work_ptr+1
worker_install_count:
    lda worker_remaining
    bne worker_install_low
    dec worker_remaining+1
worker_install_low:
    dec worker_remaining
    lda worker_remaining
    ora worker_remaining+1
    bne worker_install
    lda #0
    sta $d039
    lda #5
    sta $d03a
    ldx #0
worker_send_header:
    lda worker_header,x
    sta $d03b
    inx
    cpx #16
    bne worker_send_header
    jsr worker_maps
    lda #0
    ldy #$20
    jsr worker_register
    lda #2
    ldy #$21
    jsr worker_register
    lda #0
    ldy #$2b
    jsr worker_register
    lda #0
    jsr worker_control
    jmp render_status
worker_alloc_failed:
    jsr worker_release
    lda #3
worker_reject:
    sta worker_error
    lda #2
    sta brush_error
    jmp render_status

worker_maps:
    lda #0
    sta worker_axis
worker_map_axis:
    lda #$40
    ldx worker_axis
    beq worker_map_pointer
    lda #$80
worker_map_pointer:
    sta $d039
    lda #5
    sta $d03a
    lda #1
    sta $d03f
    lda new_width
    ldx worker_axis
    beq worker_map_limit_x
    lda new_height
worker_map_limit_x:
    sta worker_map_count
    lda brush_width
    ldx worker_axis
    beq worker_map_limit_ready
    lda brush_height
worker_map_limit_ready:
    sta worker_map_limit
    lda #0
    sta worker_index
worker_map_next:
    lda worker_index
    sta math_a
    lda #0
    sta math_a+1
    sta math_b+1
    lda transform_kind
    cmp #4
    beq worker_map_double
    cmp #5
    beq worker_map_half
    cmp #6
    beq worker_map_resize
    cmp #3
    beq worker_map_rotate
    lda worker_axis
    clc
    adc #1
    cmp transform_kind
    bne worker_map_identity
    lda worker_map_limit
    jmp worker_map_reverse
worker_map_rotate:
    lda worker_axis
    bne worker_map_identity
    lda brush_height
worker_map_reverse:
    sec
    sbc #1
    sec
    sbc worker_index
    jmp worker_map_store
worker_map_double:
    lda #2
    sta math_b
    jsr math_div
    jmp worker_map_result
worker_map_half:
    lda #2
    sta math_b
    jsr math_mul
    jmp worker_map_result
worker_map_resize:
    lda worker_map_limit
    sta math_b
    jsr math_mul
    lda math_result
    sta math_a
    lda math_result+1
    sta math_a+1
    lda worker_map_count
    sta math_b
    jsr math_div
worker_map_result:
    lda math_result
    jmp worker_map_store
worker_map_identity:
    lda worker_index
worker_map_store:
    sta $d03b
    inc worker_index
    lda worker_index
    cmp worker_map_count
    beq worker_map_axis_done
    jmp worker_map_next
worker_map_axis_done:
    inc worker_axis
    lda worker_axis
    cmp #2
    beq worker_maps_done
    jmp worker_map_axis
worker_maps_done:
    lda #0
    sta $d03f
    rts

; Upload only active original-brush bytes. Old CPU brush stays untouched.
worker_cache_transfer:
    lda #0
    sta worker_row
    sta $d035
    sta $d036
    lda #1
    sta $d03f
worker_cache_row:
    lda worker_row
    jsr cache_row_a
    lda worker_src_hi
    jsr worker_vram_row
    ldy #0
worker_cache_write:
    jsr cache_get
    sta $d03b
    iny
    cpy brush_width
    bne worker_cache_write
    inc worker_row
    lda worker_row
    cmp brush_height
    bne worker_cache_row
    lda #0
    sta $d03f
    rts

; Validate and pack output in $c800-$cdff, disjoint from driver and brush.
; This workspace is shared with disk I/O, which cancels any pending job first.
worker_stage_result:
    lda #0
    sta work_ptr
    sta worker_row
    sta $d035
    sta $d036
    lda #$c8
    sta work_ptr+1
    lda #1
    sta $d03f
worker_stage_row:
    lda worker_dst_hi
    jsr worker_vram_row
    ldx #0
worker_stage_pair:
    lda $d03b
    cmp #16
    bcs worker_stage_bad
    asl a
    asl a
    asl a
    asl a
    sta temp
    inx
    cpx worker_header+8
    bcs worker_stage_odd
    lda $d03b
    cmp #16
    bcs worker_stage_bad
    inx
    jmp worker_stage_merge
worker_stage_odd:
    lda brush_key
worker_stage_merge:
    ora temp
    ldy #0
    sta (work_ptr),y
    inc work_ptr
    bne worker_stage_advance
    inc work_ptr+1
worker_stage_advance:
    cpx worker_header+8
    bne worker_stage_pair
    inc worker_row
    lda worker_row
    cmp worker_header+9
    bne worker_stage_row
    lda #0
    sta $d03f
    clc
    rts
worker_stage_bad:
    lda #0
    sta $d03f
    sec
    rts
worker_commit_stage:
    lda #0
    sta work_ptr
    sta worker_row
    lda #$c8
    sta work_ptr+1
worker_unpack_row:
    lda worker_row
    jsr cache_row_a
    ldy #0
worker_unpack_pair:
    lda (work_ptr),y
    sta (cache_ptr),y
    iny
    cpy brush_stride
    bne worker_unpack_pair
    tya
    clc
    adc work_ptr
    sta work_ptr
    bcc worker_unpack_next_row
    inc work_ptr+1
worker_unpack_next_row:
    inc worker_row
    lda worker_row
    cmp brush_height
    bne worker_unpack_row
    rts

worker_poll:
    lda worker_busy
    bne worker_poll_active
    rts
worker_poll_active:
    ; Run/Stop cancellation, restoring the CIA selector before returning.
    lda #$ff
    sta $dc02
    lda #$7f
    sta $dc00
    lda $dc01
    and #$80
    pha
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    pla
    bne worker_check_deadline
    jmp worker_cancel
worker_check_deadline:
    dec worker_deadline
    bne worker_read_status
    lda #1
    jmp worker_fail
worker_read_status:
    lda #0
    sta $d035
    sta $d036
    lda #5
    sta $d03a
    lda #0
    sta $d039
    lda #1
    sta $d03f
    ldx #0
worker_read_reply:
    lda $d03b
    sta worker_reply,x
    inx
    cpx #16
    bne worker_read_reply
    lda #0
    sta $d03f
    lda worker_reply+4
    cmp #3
    beq worker_completed
    cmp #4
    beq worker_reply_error
    rts
worker_reply_error:
    lda #5
    jmp worker_fail
worker_completed:
    jsr worker_stop
    ldx #0
worker_check_reply:
    cpx #4
    beq worker_reply_next
    lda worker_reply,x
    cmp worker_header,x
    bne worker_corrupt
worker_reply_next:
    inx
    cpx #12
    bne worker_check_reply
    lda worker_reply+12
    bne worker_corrupt
    lda worker_reply+13
    cmp worker_seq
    bne worker_corrupt
    lda worker_reply+14
    cmp worker_header+9
    bne worker_corrupt
    lda worker_reply+15
    cmp worker_header+15
    bne worker_corrupt
    lda #4
    ldx worker_src_hi
    ldy #16
    jsr vram_owned
    bcs worker_corrupt
    lda #5
    ldx worker_dst_hi
    ldy #16
    jsr vram_owned
    bcs worker_corrupt
    jsr worker_stage_result
    bcc worker_commit
worker_corrupt:
    lda #6
    jmp worker_fail
worker_commit:
    lda worker_header+8
    sta brush_width
    clc
    adc #1
    lsr a
    sta brush_stride
    lda worker_header+9
    sta brush_height
    jsr worker_commit_stage
    lda #0
    sta worker_error
    sta brush_error
    sta worker_busy
    jsr sync_brush
    jmp worker_finish
worker_cancel:
    lda #4
worker_fail:
    sta worker_error
    jsr worker_stop
    lda #0
    sta worker_busy
    jsr sync_brush
    lda #2
    sta brush_error
worker_finish:
    jsr worker_release
    lda #1
    sta input_lock
    jmp render_status
worker_release:
    lda #4
    jsr vram_free
    lda #5
    jsr vram_free
    lda worker_lease
    beq worker_release_done
    lda #3
    jsr vram_free
    lda #1
    ldx #0
    ldy #125
    jsr vram_claim
    lda #0
    sta worker_lease
    jsr upload
    jsr set_graphics
    lda #$1b
    sta $d011
worker_release_done:
    rts
worker_abort_if_busy:
    lda worker_busy
    beq worker_abort_done
    jsr worker_cancel
worker_abort_done:
    rts
worker_wait:
    lda worker_busy
    beq worker_abort_done
    jsr frame_wait
    jsr worker_poll
    jmp worker_wait

worker_image:
.incbin "build/worker.bin"
worker_image_end:

; RGB working palette for cores with no writable RGB palette bank.
pal_rgb_shadow:
.incbin "build/palette-default.bin"
