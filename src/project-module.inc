project_dispatch:
    ldx project_action
    lda pm_dispatch_lo,x
    sta pm_dispatch+1
    lda pm_dispatch_hi,x
    sta pm_dispatch+2
pm_dispatch:
    jmp $ffff
pm_dispatch_lo: .byte <project_save,<project_load,<project_save_file,<project_load_file,<project_layers,<project_export,<project_export_file,0,0,<cold_load,<br_dialog_save,<br_dialog_load,<br_direct_save,<br_direct_load,<br_handle_dialog
pm_dispatch_hi: .byte >project_save,>project_load,>project_save_file,>project_load_file,>project_layers,>project_export,>project_export_file,0,0,>cold_load,>br_dialog_save,>br_dialog_load,>br_direct_save,>br_direct_load,>br_handle_dialog
; Large modal overlay; resident return reloads borrowed canvas RAM.
project_save:
    jsr worker_abort_if_busy
    jsr brush_preview_hide
    lda #0
    sta disk_kind
    jsr build_file_header
    jmp disk_dialog
project_load:
    jsr worker_abort_if_busy
    jsr brush_preview_hide
    lda #1
    sta disk_kind
disk_dialog:
    jsr disk_enter
    jsr prompt_filename
    lda disk_result
    bne dialog_finish
    jsr operation_message
    lda disk_kind
    bne dialog_load
    jsr ps_save_dispatch
    jmp dialog_result
dialog_load:
    jsr load_operation
dialog_result:
    jsr session_close
    jsr show_result
dialog_ack:
    jsr $ff9f
    jsr $ffe1
    beq dialog_finish
    jsr $ffe4
    cmp #13
    bne dialog_ack
dialog_finish:
    jsr session_close
    jmp disk_leave
; Direct entry points for automation: use name_buffer/name_length/device.
project_save_file:
    jsr build_file_header
    jsr disk_enter
    jsr save_operation
    jsr session_close
    jmp disk_leave
project_load_file:
    jsr disk_enter
    jsr load_operation
    jsr session_close
    jmp disk_leave
cycle_device:
    inc disk_device
    lda disk_device
    cmp #12
    bcc cycle_done
    lda #8
    sta disk_device
cycle_done:
    rts
disk_enter:
    ldx #0
disk_save_zp:
    lda $00,x
    sta saved_zp,x
    inx
    bne disk_save_zp
    jsr low_save
    jsr build_file_header
    jsr pal_yuv_backup
    ldx #47
session_capture:
    lda file_header+16,x
    sta session_palette,x
    dex
    bpl session_capture
    lda $dc00
    sta saved_cia_a
    lda $dc02
    sta saved_cia_ddr
    lda $dc03
    sta saved_cia_bddr
    lda $dd00
    sta saved_cia2_a
    lda $dd02
    sta saved_cia2_ddr
    lda #0
    sta disk_result
    sta disk_dos_code
    sta disk_serial_status
    sta disk_file_open
    sta disk_command_open
    sta disk_commit
    sta $d037
    sta $d015
    jsr pal_disk_contrast
    lda #$36
    sta $01
    ; Help strings occupy KERNAL variables while painting. CINT initializes
    ; keyboard decoding, but trusts other system variables: create a clean
    ; KERNAL page and standard memory bounds before initializing its text page.
    lda #0
    ldx #0
disk_text_context:
    sta $0200,x
    inx
    bne disk_text_context
    lda #8
    sta $0282
    lda #$a0
    sta $0284
    lda #4
    sta $0288
    ; CINT may enable DEN before its clear completes. Give it an already
    ; blank text page so no saved requester bytes can flash as characters.
    ldx #0
    lda #32
disk_preclear_text:
    sta $0400,x
    sta $0500,x
    sta $0600,x
    sta $0700,x
    inx
    bne disk_preclear_text
    jsr $ff81
    sei
    lda #$0b
    sta $d011
    lda #$36
    sta $01
    lda #$56
    sta $d03f
    lda #$49
    sta $d03f
    lda #$43
    sta $d03f
    lda #$32
    sta $d03f
    lda #0
    sta $d03f
    sta $dc03
    sta $c6
    sta $d020
    sta $d021
    lda #1
    sta $0286
    ; Make the modal text legible even with arbitrary artwork colors.
    ; All RGB entries are restored on every exit, including cancellation.
    lda #$20
    sta $d03f
    lda #0
    sta $d035
    sta $d03a
    ldx #0
dialog_contrast:
    txa
    clc
    adc #$40
    sta $d039
    lda #0
    cpx #4
    bcc dialog_contrast_write
    lda #63
dialog_contrast_write:
    sta $d03b
    inx
    cpx #3
    bne dialog_contrast_next
    inx
dialog_contrast_next:
    cpx #7
    bne dialog_contrast
    lda #0
    sta $d03f
    lda #$ff
    sta $dc02
    sta $dc00
    lda project_action
    cmp #4
    beq disk_text_ready
    lda #$1b
    sta $d011
disk_text_ready:
    rts
disk_leave:
    sei
    jsr low_restore
    ldx #2
disk_restore_zp:
    lda saved_zp,x
    sta $00,x
    inx
    bne disk_restore_zp
    lda saved_zp
    sta $00
    lda saved_zp+1
    sta $01
    lda saved_cia_ddr
    sta $dc02
    lda saved_cia_bddr
    sta $dc03
    lda #$40
    sta $dc00
    lda saved_cia2_ddr
    sta $dd02
    lda saved_cia2_a
    sta $dd00
    lda #0
    sta $d020
    sta $d021
    sta $d017
    sta $d01b
    sta $d01c
    sta $d01d
    sta preview_active
    sta preview_mode
    sta stroke
    sta last_buttons
    lda #$14
    sta $d018
    lda #8
    sta $d016
    lda #$ff
    sta $07f8
    lda #1
    sta $d015
    sta $d027
    lda #$0b
    sta $d011
    lda disk_commit
    beq disk_restore_palette
    jsr apply_file_palette
    jsr ps_apply_yuv
    jmp disk_no_palette
disk_restore_palette:
    jsr restore_session_palette
disk_no_palette:
    lda brush_valid
    beq disk_brush_ready
    jsr sync_brush
disk_brush_ready:
    jmp project_close
validate_filename:
    lda name_length
    beq filename_bad
    cmp #13
    bcs filename_bad
    ldx #0
filename_check:
    lda name_buffer,x
    jsr valid_name_char
    bcc filename_bad
    inx
    cpx name_length
    bne filename_check
    clc
    rts
filename_bad:
    lda #8
    sta disk_result
    sec
    rts
valid_name_char:
    cmp #45
    beq name_char_yes
    cmp #95
    beq name_char_yes
    cmp #48
    bcc name_char_no
    cmp #58
    bcc name_char_yes
    cmp #65
    bcc name_char_no
    cmp #91
    bcc name_char_yes
name_char_no:
    clc
    rts
name_char_yes:
    sec
    rts
open_session:
    jsr validate_filename
    bcs open_failed
    lda #0
    tax
    tay
    jsr $ffbd
    lda #15
    ldx disk_device
    ldy #15
    jsr $ffba
    jsr $ffc0
    bcs serial_error
    lda #1
    sta disk_command_open
    ldx #0
open_name_copy:
    lda name_buffer,x
    sta working_name,x
    inx
    cpx name_length
    bne open_name_copy
    ldy #0
open_suffix:
    lda project_action
    cmp #9
    bne open_not_module
    lda cold_suffix,y
    jmp open_store_suffix
open_not_module:
    cmp #10
    bcc open_native_suffix
    lda brush_suffix,y
    jmp open_store_suffix
open_native_suffix:
    lda native_suffix,y
open_store_suffix:
    sta working_name,x
    inx
    iny
    cpy #8
    bne open_suffix
    lda disk_kind
    beq open_write_name
    lda #82
    sta working_name-1,x
open_write_name:
    txa
    ldx #<working_name
    ldy #>working_name
    jsr $ffbd
    lda #2
    ldx disk_device
    ldy #2
    jsr $ffba
    jsr $ffc0
    bcs serial_error
    lda #1
    sta disk_file_open
    jsr check_dos
open_failed:
    rts
serial_error:
    jsr $ffb7
    sta disk_serial_status
    lda #2
    sta disk_result
    sec
    rts
check_dos:
    jsr $ffcc
    ldx #15
    jsr $ffc6
    bcs serial_error
    lda #0
    sta dos_length
dos_read_loop:
    jsr $ffcf
    sta io_byte
    jsr $ffb7
    sta disk_serial_status
    and #$bf
    bne serial_error
    lda io_byte
    cmp #13
    beq dos_message_end
    ldx dos_length
    sta dos_text,x
    inc dos_length
    lda dos_length
    cmp #39
    bcc dos_read_loop
dos_message_end:
    ldx dos_length
    lda #0
    sta dos_text,x
    jsr $ffcc
    lda dos_text
    sec
    sbc #48
    sta disk_dos_code
    asl a
    asl a
    clc
    adc disk_dos_code
    asl a
    sta disk_dos_code
    lda dos_text+1
    sec
    sbc #48
    clc
    adc disk_dos_code
    sta disk_dos_code
    beq dos_ok
    lda #3
    sta disk_result
    sec
    rts
dos_ok:
    clc
    rts
close_data:
    jsr $ffcc
    lda disk_file_open
    beq data_closed
    lda #2
    jsr $ffc3
    lda #0
    sta disk_file_open
data_closed:
    rts
session_close:
    jsr close_data
    lda disk_command_open
    beq session_closed
    lda #15
    jsr $ffc3
    lda #0
    sta disk_command_open
session_closed:
    jsr $ffcc
    rts
save_operation:
    lda #0
    sta disk_kind
    jsr ps_header_build
    jsr open_session
    bcc ps_save_open
    rts
ps_save_open:
    ldx #2
    jsr $ffc9
    bcc ps_save_selected
    jmp serial_error
ps_save_selected:
    jsr crc_init
    lda #0
    sta ps_header_index
ps_save_header:
    ldx ps_header_index
    lda ps_header,x
    jsr write_crc_byte
    bcs save_failed
    inc ps_header_index
    bne ps_save_header
    lda #2
    sta ps_owner
ps_save_layer:
    lda #0
    sta ps_offset
    sta ps_offset+1
    lda #$7d
    sta ps_left+1
    lda #0
    sta ps_left
    jsr ps_encode_stream
    bcs save_failed
    lda #$7d
    sta ps_offset+1
    lda #0
    sta ps_offset
    lda #$40
    sta ps_left
    lda #$1f
    sta ps_left+1
    jsr ps_encode_stream
    bcs save_failed
    inc ps_owner
    lda ps_owner
    cmp #6
    bne ps_save_layer
    lda io_crc
    jsr write_byte
    bcs save_failed
    lda io_crc+1
    jsr write_byte
    bcs save_failed
    jsr close_data
    jmp check_dos
save_failed:
    jsr close_data
    lda disk_command_open
    beq save_failure_done
    jsr check_dos
save_failure_done:
    rts
write_crc_byte:
    sta io_byte
    jsr crc_update
    lda io_byte
write_byte:
    jsr $ffd2
    jsr $ffb7
    sta disk_serial_status
    beq write_ok
    jmp serial_error
write_ok:
    clc
    rts
load_operation:
    lda #1
    sta disk_kind
    jsr open_session
    bcc ps_load_open
    rts
ps_load_open:
    ldx #2
    jsr $ffc6
    bcc ps_load_selected
    jmp serial_error
ps_load_selected:
    lda #0
    sta disk_eof
    sta header_index
    sta ps_legacy
    jsr crc_init
ps_load_first_header:
    jsr read_crc_byte
    bcs project_module_far_1x
    jmp project_module_far_0
project_module_far_1x:
    jmp load_failed
project_module_far_0:
    ldx header_index
    sta file_header,x
    sta ps_header,x
    inc header_index
    lda header_index
    cmp #64
    bne ps_load_first_header
    lda file_header+3
    cmp #49
    bne ps_load_kwp2
    jsr validate_header
    bcc project_module_far_1
    jmp load_failed
project_module_far_1:
    inc ps_legacy
    jsr ps_stage_blank
    lda #8
    sta ps_owner
    lda #0
    sta ps_offset
    sta ps_offset+1
    sta ps_left
    lda #$7d
    sta ps_left+1
    jsr ps_decode_raw
    bcc project_module_far_6
    jmp project_module_far_5
project_module_far_6:
    jmp project_module_far_4
project_module_far_5:
    jmp project_module_far_3
project_module_far_4:
    jmp project_module_far_2
project_module_far_3:
    jmp load_failed
project_module_far_2:
    jmp ps_check_crc
ps_load_kwp2:
    ldx #64
    stx ps_header_index
ps_load_header_tail:
    jsr read_crc_byte
    bcs load_failed
    ldx ps_header_index
    sta ps_header,x
    inc ps_header_index
    bne ps_load_header_tail
    jsr ps_validate_header
    bcs load_failed
    lda #8
    sta ps_owner
ps_load_layer:
    lda #0
    sta ps_offset
    sta ps_offset+1
    sta ps_left
    lda #$7d
    sta ps_left+1
    jsr ps_decode_stream
    bcs load_failed
    lda #0
    sta ps_offset
    lda #$7d
    sta ps_offset+1
    lda #$40
    sta ps_left
    lda #$1f
    sta ps_left+1
    jsr ps_decode_stream
    bcs load_failed
    inc ps_owner
    lda ps_owner
    cmp #12
    bne ps_load_layer
ps_check_crc:
    jsr read_byte
    bcs load_failed
    sta file_crc
    jsr read_byte
    bcs load_failed
    sta file_crc+1
    lda file_crc
    cmp io_crc
    bne checksum_error
    lda file_crc+1
    cmp io_crc+1
    bne checksum_error
    lda disk_eof
    beq trailing_error
    jsr close_data
    jsr check_dos
    bcs load_failed
    jmp commit_file
load_failed:
    rts
checksum_error:
    lda #6
    bne load_error
trailing_error:
    lda #7
load_error:
    sta disk_result
    sec
    rts
read_crc_byte:
    jsr read_byte
    bcs read_crc_done
    sta io_byte
    jsr crc_update
    lda io_byte
    clc
read_crc_done:
    rts
read_byte:
    lda disk_eof
    beq read_available
    lda #5
    jmp load_error
read_available:
    jsr $ffcf
    sta io_byte
    jsr $ffb7
    sta disk_serial_status
    and #$bf
    beq read_status_ok
    jmp serial_error
read_status_ok:
    lda disk_serial_status
    and #64
    sta disk_eof
    lda io_byte
    clc
    rts
validate_header:
    ldx #0
validate_fixed:
    lda file_header,x
    cmp native_header,x
    bne header_error
    inx
    cpx #12
    bne validate_fixed
    lda file_header+12
    cmp #16
    bcs header_error
    lda file_header+13
    cmp #16
    bcs header_error
    lda file_header+14
    ora file_header+15
    bne header_error
    ldx #16
validate_palette:
    lda file_header,x
    cmp #64
    bcs header_error
    inx
    cpx #64
    bne validate_palette
    clc
    rts
header_error:
    lda #4
    jmp load_error
commit_file:
    ; No serial reads remain. Publish all four staged records together.
    lda #8
    sta ps_source
    lda #2
    sta ps_dest
ps_commit_layer:
    jsr ps_copy_record
    inc ps_source
    inc ps_dest
    lda ps_source
    cmp #12
    bne ps_commit_layer
    lda ps_legacy
    bne ps_commit_legacy
    lda ps_header+11
    sta layer_active
    lda ps_header+12
    sta layer_visible
    lda ps_header+13
    sta layer_locked
    lda ps_header+14
    sta foreground
    lda ps_header+15
    sta background
    lda ps_header+16
    sta layer_backdrop
    ldx #3
ps_commit_order:
    lda ps_header+18,x
    sta layer_order,x
    dex
    bpl ps_commit_order
    ldx #31
ps_commit_names:
    lda ps_header+24,x
    sta layer_names,x
    dex
    bpl ps_commit_names
    ldx #47
ps_commit_palette:
    lda ps_header+64,x
    sta file_header+16,x
    dex
    bpl ps_commit_palette
    jmp ps_commit_done
ps_commit_legacy:
    ldx #31
ps_legacy_names:
    lda ps_default_names,x
    sta layer_names,x
    dex
    bpl ps_legacy_names
    lda #0
    sta layer_active
    sta layer_locked
    sta layer_backdrop
    ldx #3
ps_legacy_order:
    txa
    sta layer_order,x
    dex
    bpl ps_legacy_order
    lda #1
    sta layer_visible
    lda file_header+12
    sta foreground
    lda file_header+13
    sta background
ps_commit_done:
    jsr ps_commit_ranges
    lda #0
    sta undo_count
    sta undo_count+1
    sta next_slot
    sta next_slot+1
    sta vram_undo_valid
    sta layer_erase
    lda #1
    sta disk_commit
    clc
    rts
document_pointer:
    lda #0
    sta io_ptr
    lda #$40
    sta io_ptr+1
    rts
next_io_pointer:
    inc io_ptr
    bne io_pointer_more
    inc io_ptr+1
io_pointer_more:
    lda io_ptr+1
    cmp #$bd
    rts
crc_init:
    lda #$ff
    sta io_crc
    sta io_crc+1
    rts
crc_update:
    eor io_crc+1
    sta io_crc+1
    ldx #8
crc_bit:
    asl io_crc
    rol io_crc+1
    bcc crc_next
    lda io_crc
    eor #$21
    sta io_crc
    lda io_crc+1
    eor #$10
    sta io_crc+1
crc_next:
    dex
    bne crc_bit
    rts
; Modal editor uses the KERNAL context, not the painter's zero-page pointers.
prompt_filename:
    lda project_action
    cmp #10
    bcc prompt_project_text
    lda #<br_prompt
    ldy #>br_prompt
    jmp prompt_print
prompt_project_text:
    lda #<prompt_text
    ldy #>prompt_text
prompt_print:
    jsr print_string
    clc
    ldx #4
    ldy #2
    jsr $fff0
    lda disk_kind
    bne prompt_load
    lda #<save_text
    ldy #>save_text
    jmp prompt_title
prompt_load:
    lda project_action
    cmp #10
    bcc prompt_load_project
    lda #<br_load_text
    ldy #>br_load_text
    jmp prompt_title
prompt_load_project:
    lda #<load_text
    ldy #>load_text
prompt_title:
    jsr print_string
    lda #0
    sta name_editing
    jsr draw_filename
    jsr draw_device
dialog_ready:
    jsr $ff9f
    jsr $ffe1
    beq prompt_cancel
    jsr $ffe4
    beq dialog_ready
    cmp #13
    beq prompt_accept
    cmp #27
    beq prompt_cancel
    cmp #3
    beq prompt_cancel
    cmp #136
    beq prompt_drive
    cmp #20
    beq prompt_delete
    and #$7f
    cmp #97
    bcc prompt_upper
    cmp #123
    bcs prompt_upper
    sec
    sbc #32
prompt_upper:
    jsr valid_name_char
    bcc dialog_ready
    pha
    lda name_editing
    bne prompt_append
    lda #0
    sta name_length
prompt_append:
    lda #1
    sta name_editing
    pla
    ldx name_length
    cpx #12
    bcs dialog_ready
    sta name_buffer,x
    inc name_length
    jsr draw_filename
    jmp dialog_ready
prompt_delete:
    lda #1
    sta name_editing
    lda name_length
    beq dialog_ready
    dec name_length
    jsr draw_filename
    jmp dialog_ready
prompt_drive:
    jsr cycle_device
    jsr draw_device
    jmp dialog_ready
prompt_cancel:
    lda #1
    sta disk_result
    rts
prompt_accept:
    lda name_length
    beq dialog_ready
    rts
draw_filename:
    clc
    ldx #8
    ldy #2
    jsr $fff0
    lda #<blank_line
    ldy #>blank_line
    jsr print_string
    clc
    ldx #8
    ldy #2
    jsr $fff0
    lda #0
    sta name_print_index
name_print_loop:
    ldx name_print_index
    cpx name_length
    beq name_print_end
    lda name_buffer,x
    jsr $ffd2
    inc name_print_index
    jmp name_print_loop
name_print_end:
    lda #<extension_text
    ldy #>extension_text
    jmp print_string
draw_device:
    clc
    ldx #6
    ldy #10
    jsr $fff0
    lda disk_device
    cmp #10
    bcc device_single
    lda #49
    jsr $ffd2
    lda disk_device
    sec
    sbc #10
device_single:
    clc
    adc #48
    jsr $ffd2
    lda #32
    jmp $ffd2
operation_message:
    clc
    ldx #11
    ldy #2
    jsr $fff0
    lda disk_kind
    bne operation_load
    lda #<saving_text
    ldy #>saving_text
    jmp print_string
operation_load:
    lda #<loading_text
    ldy #>loading_text
    jmp print_string
show_result:
    clc
    ldx #12
    ldy #2
    jsr $fff0
    lda disk_result
    cmp #3
    bne result_other
    lda #<dos_text
    ldy #>dos_text
    jsr print_string
    jmp result_ack_text
result_other:
    asl a
    tax
    lda result_messages,x
    ldy result_messages+1,x
    jsr print_string
result_ack_text:
    lda #<ack_text
    ldy #>ack_text
    jmp print_string
print_string:
    sta io_ptr
    sty io_ptr+1
print_char:
    ldy #0
    lda (io_ptr),y
    beq print_done
    jsr $ffd2
    inc io_ptr
    bne print_char
    inc io_ptr+1
    jmp print_char
print_done:
    rts
native_suffix: .text ".KWP,S,W"
extension_text: .text ".KWP "
.byte 0
prompt_text:
.byte 147
.text "KAWARI PAINT - LAYERED PROJECT"
.byte 13,13
.text "FOUR LAYERS + RGB/YUV PALETTE"
.byte 13,13,13,13
.text "  DEVICE:     F7 TO CHANGE (8-11)"
.byte 13,13,13,13
.text "  ENTER: ACCEPT    RUN/STOP: CANCEL"
.byte 0
save_text: .text "SAVE NEW FILE - USE A NEW NAME"
.byte 0
load_text: .text "LOAD FILE - REPLACES PROJECT"
.byte 0
blank_line: .text "                    "
.byte 0
saving_text: .text "SAVING - PLEASE WAIT"
.byte 0
loading_text: .text "LOADING - PLEASE WAIT"
.byte 0
ack_text:
.byte 13,13
.text "  PRESS RETURN TO CONTINUE"
.byte 0
message_ok: .text "COMPLETE"
.byte 0
message_cancel: .text "CANCELLED"
.byte 0
message_serial: .text "DEVICE / SERIAL ERROR"
.byte 0
message_header: .text "UNSUPPORTED OR INVALID FILE"
.byte 0
message_short: .text "FILE IS INCOMPLETE"
.byte 0
message_crc: .text "CHECKSUM ERROR - ARTWORK UNCHANGED"
.byte 0
message_extra: .text "UNEXPECTED DATA AFTER FILE"
.byte 0
message_name: .text "INVALID NAME (A-Z 0-9 - _)"
.byte 0
result_messages: .word message_ok,message_cancel,message_serial,message_serial,message_header,message_short,message_crc,message_extra,message_name

.include "src/project-codec.inc"
.include "src/layer-panel.inc"
.include "src/cold-loader.inc"
.include "src/brush-files.inc"
project_module_end:
