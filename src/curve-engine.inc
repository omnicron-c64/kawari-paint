; Quadratic Bezier sampled at 1/32 intervals, rounded to nearest pixel.
; All weights are nonnegative; their sum is 1024. Hardware MUL returns
; 32 bits, so full 320x200 coordinates never overflow the accumulator.
curve_engine:
    lda #6
    sta curve_wbase
curve_segment_loop:
    lda #0
    sta curve_axis
curve_axis_loop:
    lda curve_wbase
    sta curve_wi
    lda curve_axis
    sta curve_ci
    lda #0
    sta curve_sum
    sta curve_sum+2
    lda #2
    sta curve_sum+1
    lda #3
    sta curve_terms
curve_term:
    ldx curve_ci
    lda curve_points,x
    sta math_a
    lda curve_points+1,x
    sta math_a+1
    ldx curve_wi
    lda curve_weights,x
    sta math_b
    lda curve_weights+1,x
    sta math_b+1
    jsr geometry_mul
    clc
    lda curve_sum
    adc g_result
    sta curve_sum
    lda curve_sum+1
    adc g_result+1
    sta curve_sum+1
    lda curve_sum+2
    adc g_result+2
    sta curve_sum+2
    inc curve_ci
    inc curve_ci
    inc curve_wi
    inc curve_wi
    dec curve_terms
    bne curve_term
    lsr curve_sum+2
    ror curve_sum+1
    lsr curve_sum+2
    ror curve_sum+1
    lda curve_axis
    bne curve_y_ready
    lda curve_sum+1
    sta target_x
    lda curve_sum+2
    sta target_x+1
    lda #6
    sta curve_axis
    jmp curve_axis_loop
curve_y_ready:
    lda curve_sum+1
    sta target_y
    jsr curve_segment
    lda curve_wbase
    clc
    adc #6
    sta curve_wbase
    cmp #198
    bcs curve_engine_done
    jmp curve_segment_loop
curve_engine_done:
    rts
curve_wbase: .byte 0
curve_wi: .byte 0
curve_ci: .byte 0
curve_axis: .byte 0
curve_terms: .byte 0
curve_sum: .byte 0,0,0
curve_weights:
.word 1024,0,0,961,62,1,900,120,4,841,174,9,784,224,16,729,270,25,676,312,36,625,350,49,576,384,64,529,414,81,484,440,100,441,462,121,400,480,144,361,494,169,324,504,196,289,510,225,256,512,256,225,510,289,196,504,324,169,494,361,144,480,400,121,462,441,100,440,484,81,414,529,64,384,576,49,350,625,36,312,676,25,270,729,16,224,784,9,174,841,4,120,900,1,62,961,0,0,1024

rotate_cpu:
    lda #0
    sta work_ptr
    sta worker_row
    lda #$c8
    sta work_ptr+1
rotate_cpu_row:
    lda #0
    sta brush_col
rotate_cpu_pixel:
    jsr rotation_source
    sta g_read
    lda brush_col
    lsr a
    bcs rotate_cpu_odd
    lda g_read
    asl a
    asl a
    asl a
    asl a
    sta temp
    jmp rotate_cpu_next
rotate_cpu_odd:
    lda g_read
    ora temp
    jsr rotate_cpu_store
rotate_cpu_next:
    inc brush_col
    lda brush_col
    cmp new_width
    bne rotate_cpu_pixel
    and #1
    beq rotate_cpu_next_row
    lda temp
    ora brush_key
    jsr rotate_cpu_store
rotate_cpu_next_row:
    inc worker_row
    lda worker_row
    cmp new_height
    bne rotate_cpu_row
    rts
