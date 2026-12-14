; Bounded data API: A=handle, X=$90 stash/$91 fetch. System handle 1 is
; private. Caller sets rk_cpu, rk_length and rk_object_offset. Legal CPU
; buffers: canvas $4000-$bcff, workspace $c800-$ceff, brush $e000-$e7ff.
reu_object_dma:
    sta rk_owner
    stx rk_command
    cmp #2
    bcc reu_io_bad
    cmp #16
    bcs reu_io_bad
    cpx #$90
    beq reu_io_command_ok
    cpx #$91
    bne reu_io_bad
reu_io_command_ok:
    lda reu_kernel_ready
    cmp #1
    bne reu_io_bad
    lda module_busy
    bne reu_io_bad
    ldx rk_owner
    lda reu_obj_pages,x
    beq reu_io_bad
    cmp #8
    bcs reu_io_bad
    asl a
    asl a
    asl a
    asl a
    asl a
    sta rk_limit+1
    lda #0
    sta rk_limit
    cpx #6
    bcc reu_io_layer_limit
    cpx #8
    bcc reu_io_limit
    cpx #12
    bcs reu_io_limit
reu_io_layer_limit:
    lda reu_obj_pages,x
    cmp #5
    bne reu_io_bad
    lda #$40
    sta rk_limit
    lda #$9c
    sta rk_limit+1
reu_io_limit:
    lda rk_length
    ora rk_length+1
    beq reu_io_bad
    lda rk_object_offset
    clc
    adc rk_length
    sta rk_end
    lda rk_object_offset+1
    adc rk_length+1
    bcs reu_io_bad
    cmp rk_limit+1
    bcc reu_io_cpu
    bne reu_io_bad
    lda rk_end
    cmp rk_limit
    bcc reu_io_cpu
    beq reu_io_cpu
reu_io_bad:
    sec
    rts
reu_io_cpu:
    lda rk_cpu+1
    cmp #$40
    bcc reu_io_bad
    cmp #$bd
    bcc reu_io_canvas
    cmp #$c8
    bcc reu_io_bad
    cmp #$cf
    bcc reu_io_workspace
    cmp #$e0
    bcc reu_io_bad
    cmp #$e8
    bcs reu_io_bad
    lda #$e8
    bne reu_io_cpu_limit
reu_io_workspace:
    lda module_active
    beq reu_io_workspace_free
    lda #$cb
    bne reu_io_cpu_limit
reu_io_workspace_free:
    lda #$cf
    bne reu_io_cpu_limit
reu_io_canvas:
    lda #$bd
reu_io_cpu_limit:
    sta rk_limit+1
    lda rk_cpu
    clc
    adc rk_length
    sta rk_end
    lda rk_cpu+1
    adc rk_length+1
    bcs reu_io_bad
    cmp rk_limit+1
    bcc reu_io_ready
    bne reu_io_bad
    lda rk_end
    bne reu_io_bad
reu_io_ready:
    lda rk_owner
    jsr reu_object_address
    bcs reu_io_bad
    lda rk_object_offset
    sta $df04
    lda $df05
    clc
    adc rk_object_offset+1
    sta $df05
    lda $df06
    adc #0
    sta $df06
    lda rk_cpu
    sta $df02
    lda rk_cpu+1
    sta $df03
    lda rk_length
    sta $df07
    lda rk_length+1
    sta $df08
    lda #0
    sta $df09
    sta $df0a
    lda rk_command
    sta $df01
    clc
    rts
