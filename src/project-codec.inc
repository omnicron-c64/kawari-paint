; KWP2: 256-byte header, 8 bounded RLE streams, CRC16-CCITT over encoded file.
; Each packet is count-1 (0..127) + literals, or $80|count-1 + repeated byte.
; File buffers occupy borrowed canvas RAM. Live layers and undo stay in REU.
ps_header_build:
    lda #0
    ldx #0
ps_header_zero:
    sta ps_header,x
    inx
    bne ps_header_zero
    ldx #10
ps_header_fixed:
    lda ps_magic,x
    sta ps_header,x
    dex
    bpl ps_header_fixed
    lda layer_active
    sta ps_header+11
    lda layer_visible
    sta ps_header+12
    lda layer_locked
    sta ps_header+13
    lda foreground
    sta ps_header+14
    lda background
    sta ps_header+15
    lda layer_backdrop
    sta ps_header+16
    php
    sei
    lda #$35
    sta $01
    lda pal_yuv_on
    sta ps_header+17
    lda #$36
    sta $01
    plp
    ldx #3
ps_header_order:
    lda layer_order,x
    sta ps_header+18,x
    dex
    bpl ps_header_order
    ldx #31
ps_header_names:
    lda layer_names,x
    sta ps_header+24,x
    dex
    bpl ps_header_names
    ldx #47
ps_header_palette:
    lda session_palette,x
    sta ps_header+64,x
    lda $c8b0,x
    sta ps_header+112,x
    dex
    bpl ps_header_palette
    ldx #19
ps_header_ranges:
    lda range_config,x
    cmp ps_range_defaults,x
    bne ps_header_range_extension
    dex
    bpl ps_header_ranges
    rts
ps_header_range_extension:
    ldx #3
ps_header_range_tag:
    lda ps_range_magic,x
    sta ps_header+160,x
    dex
    bpl ps_header_range_tag
    ldx #19
ps_header_range_data:
    lda range_config,x
    sta ps_header+164,x
    dex
    bpl ps_header_range_data
    rts
ps_validate_header:
    ldx #10
ps_validate_magic:
    lda ps_header,x
    cmp ps_magic,x
    bne project_codec_far_7
    jmp project_codec_far_3
project_codec_far_7:
    jmp ps_header_bad
project_codec_far_3:
    dex
    bpl ps_validate_magic
    lda ps_header+11
    cmp #4
    bcs ps_header_bad
    lda ps_header+12
    ora ps_header+13
    ora ps_header+14
    ora ps_header+15
    ora ps_header+16
    cmp #16
    bcs ps_header_bad
    lda ps_header+17
    cmp #2
    bcs ps_header_bad
    lda #0
    sta ps_seen
    ldx #3
ps_validate_order:
    lda ps_header+18,x
    cmp #4
    bcs ps_header_bad
    tay
    lda ui_bit_masks,y
    and ps_seen
    bne ps_header_bad
    lda ui_bit_masks,y
    ora ps_seen
    sta ps_seen
    dex
    bpl ps_validate_order
    ldx #31
ps_validate_names:
    lda ps_header+24,x
    cmp #32
    bcc ps_header_bad
    cmp #96
    bcs ps_header_bad
    dex
    bpl ps_validate_names
    ldx #47
ps_validate_rgb:
    lda ps_header+64,x
    cmp #64
    bcs ps_header_bad
    dex
    bpl ps_validate_rgb
    lda ps_header+22
    ora ps_header+23
    bne ps_header_bad
    ldx #56
ps_validate_reserved1:
    lda ps_header,x
    bne ps_header_bad
    inx
    cpx #64
    bne ps_validate_reserved1
    jsr ps_validate_ranges
    bcs ps_header_bad
    ldx #184
ps_validate_reserved2:
    lda ps_header,x
    bne ps_header_bad
    inx
    bne ps_validate_reserved2
    clc
    rts
ps_header_bad:
    jmp header_error
; Size the next chunk, maximum 256 bytes. Nonzero low-byte means final tail.
ps_chunk_size:
    lda #0
    sta ps_chunk
    lda #1
    sta ps_chunk+1
    lda ps_left+1
    bne ps_chunk_done
    lda ps_left
    sta ps_chunk
    lda #0
    sta ps_chunk+1
ps_chunk_done:
    rts
ps_dma:
    php
    sei
    sta ps_command
    lda #$35
    sta $01
    lda ps_owner
    jsr reu_object_address
    lda ps_offset
    sta $df04
    lda $df05
    clc
    adc ps_offset+1
    sta $df05
    lda $df06
    adc #0
    sta $df06
    lda #0
    sta $df02
    sta $df09
    sta $df0a
    lda #$40
    sta $df03
    lda ps_chunk
    sta $df07
    lda ps_chunk+1
    sta $df08
    lda ps_command
    sta $df01
    lda #$36
    sta $01
    plp
    rts
ps_advance:
    lda ps_offset
    clc
    adc ps_chunk
    sta ps_offset
    lda ps_offset+1
    adc ps_chunk+1
    sta ps_offset+1
    lda ps_left
    sec
    sbc ps_chunk
    sta ps_left
    lda ps_left+1
    sbc ps_chunk+1
    sta ps_left+1
    ora ps_left
    rts
ps_encode_stream:
    jsr ps_chunk_size
    lda #$91
    jsr ps_dma
    lda ps_chunk
    sta ps_buf_left
    lda ps_chunk+1
    sta ps_buf_left+1
    lda #0
    sta ps_pos
ps_encode_packet:
    lda #128
    ldx ps_buf_left+1
    bne ps_encode_limit
    cmp ps_buf_left
    bcc ps_encode_limit
    lda ps_buf_left
ps_encode_limit:
    sta ps_limit
    ldx ps_pos
    lda $4000,x
    sta ps_value
    lda #1
    sta ps_count
ps_encode_run_scan:
    lda ps_count
    cmp ps_limit
    beq ps_encode_run_check
    inx
    lda $4000,x
    cmp ps_value
    bne ps_encode_run_check
    inc ps_count
    bne ps_encode_run_scan
ps_encode_run_check:
    lda ps_count
    cmp #3
    bcs ps_encode_run
    lda #1
    sta ps_count
ps_encode_literal_scan:
    lda ps_count
    cmp ps_limit
    beq ps_encode_literal_ready
    ; A following run can terminate a literal only if three bytes remain.
    lda ps_buf_left+1
    bne ps_encode_literal_probe
    lda ps_buf_left
    sec
    sbc ps_count
    cmp #3
    bcc ps_encode_literal_advance
ps_encode_literal_probe:
    lda ps_pos
    clc
    adc ps_count
    tax
    lda $4000,x
    cmp $4001,x
    bne ps_encode_literal_advance
    cmp $4002,x
    beq ps_encode_literal_ready
ps_encode_literal_advance:
    inc ps_count
    bne ps_encode_literal_scan
ps_encode_literal_ready:
    lda ps_count
    sec
    sbc #1
    jsr write_crc_byte
    bcs ps_codec_fail
    lda #0
    sta ps_i
ps_encode_literals:
    ldx ps_pos
    lda $4000,x
    jsr write_crc_byte
    bcs ps_codec_fail
    inc ps_pos
    inc ps_i
    lda ps_i
    cmp ps_count
    bne ps_encode_literals
    jmp ps_encode_next
ps_encode_run:
    lda ps_count
    sec
    sbc #1
    ora #128
    jsr write_crc_byte
    bcs ps_codec_fail
    lda ps_value
    jsr write_crc_byte
    bcs ps_codec_fail
    lda ps_pos
    clc
    adc ps_count
    sta ps_pos
ps_encode_next:
    lda ps_buf_left
    sec
    sbc ps_count
    sta ps_buf_left
    lda ps_buf_left+1
    sbc #0
    sta ps_buf_left+1
    ora ps_buf_left
    bne project_codec_far_8
    jmp project_codec_far_4
project_codec_far_8:
    jmp ps_encode_packet
project_codec_far_4:
    jsr ps_advance
    bne project_codec_far_9
    jmp project_codec_far_5
project_codec_far_9:
    jmp ps_encode_stream
project_codec_far_5:
    clc
ps_codec_fail:
    rts
ps_decode_stream:
    lda #0
    sta ps_pos
ps_decode_packet:
    jsr read_crc_byte
    bcs ps_decode_fail
    sta ps_control
    and #127
    clc
    adc #1
    sta ps_count
    lda ps_left+1
    bne ps_decode_count_ok
    lda ps_left
    cmp ps_count
    bcc ps_decode_bad
ps_decode_count_ok:
    lda ps_control
    bpl ps_decode_literal
    jsr read_crc_byte
    bcs ps_decode_fail
    sta ps_value
ps_decode_run:
    lda ps_value
    jsr ps_emit
    dec ps_count
    bne ps_decode_run
    beq ps_decode_next
ps_decode_literal:
    jsr read_crc_byte
    bcs ps_decode_fail
    jsr ps_emit
    dec ps_count
    bne ps_decode_literal
ps_decode_next:
    lda ps_left
    ora ps_left+1
    bne ps_decode_packet
    jmp ps_flush_tail
ps_decode_bad:
    jmp header_error
ps_decode_fail:
    rts
ps_decode_raw:
    lda #0
    sta ps_pos
ps_raw_byte:
    jsr read_crc_byte
    bcs ps_decode_fail
    jsr ps_emit
    lda ps_left
    ora ps_left+1
    bne ps_raw_byte
ps_flush_tail:
    lda ps_pos
    beq ps_tail_done
    sta ps_chunk
    lda #0
    sta ps_chunk+1
    lda #$90
    jsr ps_dma
ps_tail_done:
    clc
    rts
ps_emit:
    ldx ps_pos
    sta $4000,x
    lda ps_left
    bne ps_emit_count
    dec ps_left+1
ps_emit_count:
    dec ps_left
    inc ps_pos
    bne ps_emit_done
    lda #0
    sta ps_chunk
    lda #1
    sta ps_chunk+1
    lda #$90
    jsr ps_dma
    inc ps_offset+1
ps_emit_done:
    rts
; Initialize KWP1's three empty layers and its opaque base coverage in staging.
ps_stage_blank:
    php
    sei
    lda #8
    sta ps_owner
ps_blank_record:
    lda #$35
    sta $01
    lda ps_owner
    jsr reu_object_address
    lda #<rk_zero
    sta $df02
    lda #>rk_zero
    sta $df03
    lda #$40
    sta $df07
    lda #$9c
    sta $df08
    lda #0
    sta $df09
    lda #$80
    sta $df0a
    lda #$90
    sta $df01
    inc ps_owner
    lda ps_owner
    cmp #12
    bne ps_blank_record
    lda #8
    jsr reu_object_address
    jsr layer_mask_address
    lda #<rk_opaque
    sta $df02
    lda #>rk_opaque
    sta $df03
    lda #$40
    sta $df07
    lda #$1f
    sta $df08
    lda #$90
    sta $df01
    lda #0
    sta $df0a
    lda #$36
    sta $01
    plp
    rts
ps_copy_record:
    lda #0
    sta ps_offset
    sta ps_offset+1
    lda #$40
    sta ps_left
    lda #$9c
    sta ps_left+1
ps_copy_chunk:
    jsr ps_chunk_size
    lda ps_source
    sta ps_owner
    lda #$91
    jsr ps_dma
    lda ps_dest
    sta ps_owner
    lda #$90
    jsr ps_dma
    jsr ps_advance
    bne ps_copy_chunk
    rts
ps_apply_yuv:
    lda ps_legacy
    bne ps_yuv_done
    lda ps_header+17
    beq ps_yuv_done
    lda pal_yuv_on
    beq ps_yuv_done
    lda #0
    sta ps_i
ps_yuv_byte:
    ldx ps_i
    lda ps_header+112,x
    pha
    txa
    clc
    adc #$a0
    sta pal_address
    pla
    jsr pal_overlay_write
    inc ps_i
    lda ps_i
    cmp #48
    bne ps_yuv_byte
ps_yuv_done:
    rts
ps_default_names: .text "LAYER 1 LAYER 2 LAYER 3 LAYER 4 "
ps_magic: .text "KWP2"
.byte 2,2,64,1,200,0,4
ps_header:
.incbin "build/zero256.bin"
ps_header_index: .byte 0
ps_owner: .byte 0
ps_source: .byte 0
ps_dest: .byte 0
ps_offset: .word 0
ps_left: .word 0
ps_chunk: .word 0
ps_buf_left: .word 0
ps_command: .byte 0
ps_pos: .byte 0
ps_count: .byte 0
ps_control: .byte 0
ps_value: .byte 0
ps_i: .byte 0
ps_seen: .byte 0
ps_legacy: .byte 0

ps_limit: .byte 0

ps_range_magic: .text "PCR1"
ps_validate_ranges:
    lda #0
    ldx #23
ps_range_any:
    ora ps_header+160,x
    dex
    bpl ps_range_any
    cmp #0
    beq ps_range_valid
    ldx #3
ps_range_tag:
    lda ps_header+160,x
    cmp ps_range_magic,x
    bne ps_range_invalid
    dex
    bpl ps_range_tag
    lda ps_header+164
    cmp #4
    bcs ps_range_invalid
    lda ps_header+165
    cmp #3
    bcs ps_range_invalid
    lda ps_header+166
    ora ps_header+167
    cmp #2
    bcs ps_range_invalid
    ldx #0
ps_range_fields:
    lda ps_header+168,x
    cmp #16
    bcs ps_range_invalid
    cmp ps_header+169,x
    bcc ps_range_high
    bne ps_range_invalid
ps_range_high:
    lda ps_header+169,x
    cmp #16
    bcs ps_range_invalid
    lda ps_header+170,x
    beq ps_range_invalid
    cmp #61
    bcs ps_range_invalid
    lda ps_header+171,x
    cmp #2
    bcs ps_range_invalid
    inx
    inx
    inx
    inx
    cpx #16
    bne ps_range_fields
ps_range_valid:
    clc
    rts
ps_range_invalid:
    sec
    rts
ps_commit_ranges:
    php
    sei
    lda #$35
    sta $01
    ldx #19
ps_commit_range_defaults:
    lda ps_range_defaults,x
    sta range_config,x
    dex
    bpl ps_commit_range_defaults
    lda ps_legacy
    bne ps_range_committed
    lda ps_header+160
    cmp #80
    bne ps_range_committed
    ldx #19
ps_commit_range_byte:
    lda ps_header+164,x
    sta range_config,x
    dex
    bpl ps_commit_range_byte
ps_range_committed:
    lda #0
    sta cycle_ready
    lda #$36
    sta $01
    plp
    rts

ps_range_defaults: .byte 0,0,0,0,0,15,6,0,0,15,6,0,0,15,6,0,0,15,6,0
