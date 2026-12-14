; Auxiliary 6502 image. All addresses are VRAM, not C64 RAM or I/O.
; Pages 0/1 are private zero page/stack. Code ends before mailbox page 5.
src = $02
dst = $04
sx = $06
sy = $07
out_x = $08
out_y = $09
.org $0200
worker_entry:
    sei
    cld
    ldx #$ff
    txs
    lda $0500
    cmp #$4b
    bne worker_bad_header
    lda $0501
    cmp #$57
    bne worker_bad_header
    lda $0502
    cmp #1
    bne worker_bad_header
    lda $0504
    cmp #1
    bne worker_bad_header
    jmp worker_check_operation
worker_bad_header:
    lda #3
    jmp worker_failure
worker_check_operation:
    lda $0505
    beq worker_bad_header
    cmp #7
    bcs worker_bad_header
    lda $050f
    cmp #$7a
    beq worker_region_limit_ok
    cmp #$7d
    bne worker_bad_header
worker_region_limit_ok:
    ldx #10
worker_check_regions:
    lda $0500,x
    cmp #6
    bcc worker_bad_header
    clc
    adc #16
    bcs worker_bad_header
    cmp $050f
    bcc worker_region_ok
    bne worker_bad_header
worker_region_ok:
    inx
    cpx #12
    bne worker_check_regions
    lda $050a
    sec
    sbc $050b
    bcs worker_distance
    eor #$ff
    clc
    adc #1
worker_distance:
    cmp #16
    bcc worker_bad_header
    ldx #6
worker_check_sizes:
    lda $0500,x
    beq worker_bad_header
    cmp #65
    bcs worker_bad_header
    inx
    cpx #10
    bne worker_check_sizes
    lda #2
    sta $0504
    lda #0
    sta out_y
worker_row:
    lda out_y
    lsr a
    lsr a
    clc
    adc $050b
    sta dst+1
    lda out_y
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta dst
    lda #0
    sta out_x
    jmp worker_pixel
worker_pixel:
    ldx out_x
    lda $0540,x
    sta sx
    ldx out_y
    lda $0580,x
    sta sy
    lda $0505
    cmp #3
    bne worker_coords
    lda sx
    ldx sy
    sta sy
    stx sx
worker_coords:
    lda sx
    cmp $0506
    bcs worker_bad_data
    lda sy
    cmp $0507
    bcs worker_bad_data
    lsr a
    lsr a
    clc
    adc $050a
    sta src+1
    lda sy
    asl a
    asl a
    asl a
    asl a
    asl a
    asl a
    sta src
    ldy sx
    lda (src),y
    cmp #16
    bcs worker_bad_data
    ldy out_x
    sta (dst),y
    inc out_x
    lda out_x
    cmp $0508
    bne worker_pixel
    inc out_y
    lda out_y
    sta $050e
    cmp $0509
    beq worker_success
    jmp worker_row
worker_bad_data:
    lda #2
worker_failure:
    sta $050c
    lda $0503
    sta $050d
    lda #4
    sta $0504
    jmp worker_park
worker_success:
    lda #0
    sta $050c
    lda $0503
    sta $050d
    lda #3
    sta $0504
worker_park:
    jmp worker_park
worker_end:
