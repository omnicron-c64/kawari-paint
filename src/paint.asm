; Kawari Paint 0.15.0. Dedicated native 6510 application.
; Required 512KB REU. Canvas $4000-$bcff; packed brush $e000-$e7ff.
; Resident services $e800-$efff; palette code overlay $cb00-$ceff.
ui_str = $f1
ptr = $e0
addr = $e2
px = $e4
py = $e6
ink = $e7
temp = $e8
delta = $e9
.org $0200
.incbin "build/extra-strings-0.bin"
.org $0334
.include "src/prefs.inc"
.incbin "build/extra-strings-3.bin"
prefs_end:
.org $0801
.word $080b
.word 10
.byte $9e
.text "2064"
.byte 0
.word 0
.org $0810
entry:
    sei
    cld
    ldx #$ff
    txs
    lda #$35
    sta $01
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda $dc0d
    lda $dd0d
    lda #0
    sta $d01a
    sta $d015
    sta $d011
    lda #<interrupt
    sta $fffa
    sta $fffe
    lda #>interrupt
    sta $fffb
    sta $ffff
    jsr relocate_extension
    lda #$56
    sta $d03f
    lda #$49
    sta $d03f
    lda #$43
    sta $d03f
    lda #$32
    sta $d03f
    lda #0
    sta $d035
    sta $d03a
    lda #$83
    sta $d039
    lda #$20
    sta $d03f
    lda $d03b
    cmp #1
    beq version_minor
    jmp unsupported
version_minor:
    lda #$84
    sta $d039
    lda $d03b
    cmp #20
    bcs version_ok
    jmp unsupported
version_ok:
    ; A C64 reset can leave the optional graphics coprocessor running.
    ; Hold it in reset before touching its shared VRAM. Stock Kawari
    ; builds without the coprocessor ignore this overlay register.
    lda #$22
    sta $d039
    lda #1
    sta $d03b
    lda #0
    sta $d03f
    sta $d038
    sta $d020
    sta $d021
    sta $d017
    sta $d01b
    sta $d01c
    sta $d01d
    lda $dd02
    ora #3
    sta $dd02
    lda $dd00
    ora #3
    sta $dd00
    lda #$14
    sta $d018
    lda #8
    sta $d016
    lda #$ff
    sta $07f8
    lda #1
    sta $d027
    sta $d015
    lda #$c0
    sta $dc02
    lda #0
    sta $dc03
    lda #$40
    sta $dc00
    jsr reu_detect
    jsr reu_kernel_init
    lda #0
    jsr fill_document
    jsr vram_init
    jsr layer_init
    jsr upload
    jsr set_graphics
    jsr pointer_init
    lda #$1b
    sta $d011
    jsr mouse_baseline
ready:
    jsr frame_wait
    jsr cycle_tick
    jsr worker_poll
    lda worker_busy
    beq ready_tools
    jsr input
    jsr cursor
    jmp ready
ready_tools:
    jsr keyboard
    jsr input
    jsr dispatch
    jsr layer_refresh
    jsr cursor
    jsr brush_preview_show
    jmp ready
interrupt:
    rti
relocate_extension:
    lda #$34
    sta $01
    ldx #0
relocate_geometry_byte:
    lda $4700,x
    sta $d000,x
    lda $4800,x
    sta $d100,x
    lda $4900,x
    sta $d200,x
    lda $4a00,x
    sta $d300,x
    lda $4b00,x
    sta $d400,x
    lda $4c00,x
    sta $d500,x
    lda $4d00,x
    sta $d600,x
    lda $4e00,x
    sta $d700,x
    lda $4f00,x
    sta $d800,x
    lda $5000,x
    sta $d900,x
    lda $5100,x
    sta $da00,x
    lda $5200,x
    sta $db00,x
    lda $5300,x
    sta $dc00,x
    lda $5400,x
    sta $dd00,x
    lda $5500,x
    sta $de00,x
    lda $5600,x
    sta $df00,x
    lda $5700,x
    sta $f000,x
    lda $5800,x
    sta $f100,x
    lda $5900,x
    sta $f200,x
    lda $5a00,x
    sta $f300,x
    lda $5b00,x
    sta $f400,x
    lda $5c00,x
    sta $f500,x
    lda $5d00,x
    sta $f600,x
    lda $5e00,x
    sta $f700,x
    lda $6200,x
    sta $f800,x
    lda $6300,x
    sta $f900,x
    lda $6400,x
    sta $fa00,x
    lda $6500,x
    sta $fb00,x
    lda $6600,x
    sta $fc00,x
    lda $6700,x
    sta $fd00,x
    lda $6800,x
    sta $fe00,x
    inx
    beq relocate_geometry_done
    jmp relocate_geometry_byte
relocate_geometry_done:
    jsr relocate_extras
    lda #$35
    sta $01
    rts
relocate_ui_events:
    ldx #0
relocate_extension_byte:
    lda $4000,x
    sta $c100,x
    lda $4100,x
    sta $c200,x
    lda $4200,x
    sta $c300,x
    lda $4300,x
    sta $c400,x
    lda $4400,x
    sta $c500,x
    lda $4500,x
    sta $c600,x
    lda $4600,x
    sta $c700,x
    inx
    bne relocate_extension_byte
    ldx #0
relocate_ui_byte:
    lda $5f00,x
    sta $bd00,x
    lda $6000,x
    sta $be00,x
    lda $6100,x
    sta $bf00,x
    inx
    bne relocate_ui_byte
    rts
unsupported:
    lda #0
    sta $d037
    lda #2
    sta $d020
    lda #$1b
    sta $d011
    ldx #0
error_text:
    lda error_message,x
    beq error_stop
    and #$3f
    sta $0400,x
    lda #1
    sta $d800,x
    inx
    bne error_text
error_stop:
    jmp error_stop
error_message:
.text "KAWARI 1.20 REQUIRED - RESET"
.byte 0
frame_wait:
    bit $d011
    bmi frame_wait
frame_bottom:
    bit $d011
    bpl frame_bottom
    rts
; Upload the authoritative CPU shadow, no DMA timing assumptions.
upload:
    lda worker_busy
    beq upload_idle
    rts
upload_idle:
    jsr vram_ensure
    lda #0
    sta brush_preview_active
    jsr layer_dirty_all
    jsr layer_compose
    jmp render_ui
upload_page:
    sta $d03a
    lda #1
    sta $d03f
    lda #0
    sta $d035
    sta $d039
    sta ptr
    lda #$40
    sta ptr+1
    ldy #0
upload_loop:
    lda (ptr),y
    sta $d03b
    iny
    bne upload_loop
    inc ptr+1
    lda ptr+1
    cmp #$bd
    bne upload_loop
    lda #0
    sta $d03f
    rts
; Plot px (9 bit), py, ink. Normal paint merges the CPU shadow; floating
; feedback merges VRAM so earlier preview pixels in the same byte survive.
plot:
    ldy py
    lda px+1
    lsr a
    lda px
    ror a
    clc
    adc row_lo,y
    sta addr
    lda row_hi,y
    adc #0
    sta addr+1
    clc
    adc #$40
    sta ptr+1
    lda addr
    sta ptr
    ldy #0
    lda preview_mode
    cmp #2
    bne plot_edit
    jsr layer_composite_byte
    ldy #0
    jmp plot_pixel_display
plot_edit:
    jsr shade_native
    bcc plot_shade_ready
    rts
plot_shade_ready:
    lda px
    and #1
    bne plot_odd
    lda preview_mode
    beq plot_even_ink
    lda (ptr),y
    eor #$f0
    and #$f0
    sta temp
    jsr preview_fetch
    and #15
    ora temp
    jmp plot_pixel_display
plot_even_ink:
    lda ink
    asl a
    asl a
    asl a
    asl a
    sta temp
    jsr plot_base
    and #15
    ora temp
    jmp plot_write
plot_odd:
    lda preview_mode
    beq plot_odd_ink
    lda (ptr),y
    eor #15
    and #15
    sta temp
    jsr preview_fetch
    and #$f0
    ora temp
    jmp plot_pixel_display
plot_odd_ink:
    jsr plot_base
    and #$f0
    ora ink
plot_write:
    ldx preview_mode
    bne plot_pixel_display
    ldx brush_preview_drawing
    bne plot_pixel_display
    pha
    jsr layer_can_paint
    pla
    bcs plot_done
    sta (ptr),y
    jsr layer_cover_pixel
    rts
plot_pixel_display:
    pha
    jsr display_inside
    pla
    bcc plot_done
plot_display:
    ldx addr
    stx $d039
    pha
    lda addr+1
    clc
    adc canvas_base
    sta $d03a
    pla
    sta $d03b
plot_done:
    rts
plot_base:
    lda brush_preview_drawing
    bne preview_fetch
    lda (ptr),y
    rts
preview_fetch:
    ldx addr
    stx $d039
    lda addr+1
    clc
    adc canvas_base
    sta $d03a
    lda $d03b
    rts
cursor:
    jsr pointer_refresh
    lda pointer_x
    clc
    adc #24
    sta $d000
    sta $d002
    sta $d004
    lda pointer_x+1
    adc #0
    and #1
    beq cursor_msb
    lda #7
cursor_msb:
    sta $d010
    lda pointer_y
    clc
    adc #50
    sta $d001
    sta $d003
    sta $d005
    rts
mouse_baseline:
    lda $d419
    and #$7e
    sta old_mx
    lda $d41a
    and #$7e
    sta old_my
    rts
input:
    lda #0
    sta buttons
    lda input_mode
    beq mouse_input
    lda $dc00
    sta joy
    and #$10
    bne joy_move
    inc buttons
joy_move:
    lda joy
    and #4
    bne joy_right
    lda joy_step
    eor #$ff
    clc
    adc #1
    jsr move_x
joy_right:
    lda joy
    and #8
    bne joy_up
    lda joy_step
    jsr move_x
joy_up:
    lda joy
    and #1
    bne joy_down
    lda joy_step
    eor #$ff
    clc
    adc #1
    jsr move_y
joy_down:
    lda joy
    and #2
    bne input_end
    lda joy_step
    jsr move_y
input_end:
    rts
mouse_input:
    jsr mouse_wait
    lda $dc01
    sta joy
    and #$10
    bne mouse_right
    inc buttons
mouse_right:
    lda joy
    and #1
    bne mouse_motion
    lda buttons
    ora #2
    sta buttons
mouse_motion:
    lda $d419
    and #$7e
    tax
    sec
    sbc old_mx
    stx old_mx
    jsr mouse_delta
    jsr move_x
    lda $d41a
    and #$7e
    tax
    sec
    sbc old_my
    stx old_my
    jsr mouse_delta
    eor #$ff
    clc
    adc #1
    jmp move_y
; Signed modulo-128 delta / 2, suppress SID least-bit noise.
mouse_delta:
    and #$7f
    cmp #$40
    bcc mouse_positive
    ora #$80
mouse_positive:
    cmp #$80
    ror a
    rts
; Let SID finish conversion after keyboard scans changed its port selector.
mouse_wait:
    ldx #205
mouse_wait_loop:
    dex
    bne mouse_wait_loop
    rts
move_x:
    sta delta
    ldx #0
    cmp #$80
    bcc move_x_add
    dex
move_x_add:
    clc
    adc pointer_x
    sta pointer_x
    txa
    adc pointer_x+1
    sta pointer_x+1
    bmi x_zero
    cmp #1
    bcc x_done
    bne x_max
    lda pointer_x
    cmp #64
    bcc x_done
x_max:
    lda #1
    sta pointer_x+1
    lda #63
    sta pointer_x
x_done:
    rts
x_zero:
    lda #0
    sta pointer_x
    sta pointer_x+1
    rts
move_y:
    cmp #$80
    bcs y_add_negative
    clc
    adc pointer_y
    bcs y_max
    cmp #200
    bcs y_max
    sta pointer_y
    rts
y_add_negative:
    clc
    adc pointer_y
    bcc y_zero
    sta pointer_y
    rts
y_max:
    lda #199
    sta pointer_y
    rts
y_zero:
    lda #0
    sta pointer_y
    rts
inside:
    lda ui_visible
    bne inside_window
    sec
    rts
inside_window:
    lda pointer_y
    cmp #14
    bcc not_inside
    cmp #182
    bcs not_inside
    lda pointer_x+1
    beq inside_low
    lda pointer_x
    cmp #18
    bcs not_inside
    sec
    rts
inside_low:
    lda pointer_x
    cmp #4
    rts
not_inside:
    clc
    rts
choose_pen:
    jmp ui_choose_continuous
choose_eraser:
    lda #1
    sta eraser
    jmp render_status
choose_mouse:
    lda #0
    sta input_mode
    sta stroke
    jsr mouse_wait
    jsr mouse_baseline
    jmp render_status
choose_joy:
    lda #1
    sta input_mode
    lda #0
    sta stroke
    jmp render_status
; REU one-byte DMA used by reversible alias probe. Bank in probe_bank.
probe_transfer:
    pha
    lda #$f0
    sta $df02
    lda #2
    sta $df03
    lda #0
    sta $df04
    sta $df05
    sta $df08
    sta $df09
    sta $df0a
    lda probe_bank
    sta $df06
    lda #1
    sta $df07
    pla
    sta $df01
    rts
probe_stash:
    lda #$90
    jmp probe_transfer
probe_fetch:
    lda #$91
    jmp probe_transfer
reu_detect:
    lda #0
    sta probe_bank
    sta reu_present
    sta capacity
    sta capacity+1
    sta $02f0
    jsr probe_fetch
    lda $02f0
    sta probe_base
    lda #$55
    sta $02f0
    jsr probe_stash
    lda #0
    sta $02f0
    jsr probe_fetch
    lda $02f0
    cmp #$55
    beq probe_first_ok
    jmp probe_failed
probe_first_ok:
    lda #$aa
    sta $02f0
    jsr probe_stash
    lda #0
    sta $02f0
    jsr probe_fetch
    lda $02f0
    cmp #$aa
    beq probe_second_ok
    jmp probe_failed
probe_second_ok:
    lda #1
    sta reu_present
    lda #2
    sta candidate
probe_size:
    lda candidate
    sta probe_bank
    jsr probe_fetch
    lda $02f0
    sta probe_other
    lda #0
    sta probe_bank
    lda #$55
    sta $02f0
    jsr probe_stash
    lda candidate
    sta probe_bank
    lda #$aa
    sta $02f0
    jsr probe_stash
    lda #0
    sta probe_bank
    jsr probe_fetch
    lda $02f0
    sta probe_result
    cmp #$aa
    beq probe_restore
    ; A 1764 decodes 512 KB but has only 256 KB of DRAM. Its upper
    ; half floats instead of aliasing bank zero. Force the REU bus
    ; latch to $55 via a valid store before checking candidate $aa.
    lda #$55
    sta $02f0
    jsr probe_stash
    lda candidate
    sta probe_bank
    jsr probe_fetch
    lda $02f0
    cmp #$aa
    beq probe_restore
    lda #$aa
    sta probe_result
probe_restore:
    lda candidate
    sta probe_bank
    lda probe_other
    sta $02f0
    jsr probe_stash
    lda #0
    sta probe_bank
    lda probe_base
    sta $02f0
    jsr probe_stash
    lda probe_result
    cmp #$aa
    beq probe_capacity
    asl candidate
    beq probe_maximum
    jmp probe_size
probe_maximum:
    lda #0
    sta capacity
    lda #2
    sta capacity+1
    rts
probe_capacity:
    lda candidate
    asl a
    sta capacity
    lda #0
    rol a
    sta capacity+1
    rts
probe_failed:
    lda probe_base
    sta $02f0
    jsr probe_stash
    rts
reu_setup:
    jsr reu_slot_guard
    rts
snapshot:
    jsr layer_can_paint
    bcc snapshot_paint_allowed
    rts
snapshot_paint_allowed:
    jsr worker_abort_if_busy
    jsr layer_flush_active
snapshot_from_reu:
    jsr reu_history_guard
    bcc reu_snapshot_valid
    rts
reu_snapshot_valid:
    lda next_slot
    sta slot
    lda next_slot+1
    sta slot+1
    jsr layer_history_store
    inc next_slot
    bne snapshot_limit
    inc next_slot+1
snapshot_limit:
    lda next_slot
    cmp capacity
    bne snapshot_count
    lda next_slot+1
    cmp capacity+1
    bne snapshot_count
    lda #0
    sta next_slot
    sta next_slot+1
snapshot_count:
    lda undo_count
    cmp capacity
    bne count_grow
    lda undo_count+1
    cmp capacity+1
    beq snapshot_done
count_grow:
    inc undo_count
    bne snapshot_done
    inc undo_count+1
snapshot_done:
    rts
undo:
    jsr layer_flush_active
reu_undo:
    jsr reu_history_guard
    bcc reu_undo_valid
    rts
reu_undo_valid:
    lda undo_count
    ora undo_count+1
    beq undo_done
    lda next_slot
    ora next_slot+1
    bne undo_previous
    lda capacity
    sta next_slot
    lda capacity+1
    sta next_slot+1
undo_previous:
    lda next_slot
    bne undo_low
    dec next_slot+1
undo_low:
    dec next_slot
    lda next_slot
    sta slot
    lda next_slot+1
    sta slot+1
    jsr layer_history_restore
    jsr layer_fetch_active
    lda undo_count
    bne undo_count_low
    dec undo_count+1
undo_count_low:
    dec undo_count
    lda #0
    sta stroke
    jmp upload
undo_done:
    rts
pointer_x: .word 140
pointer_y: .byte 90
draw_x: .word 140
draw_y: .byte 90
foreground: .byte 1
eraser: .byte 0
input_mode: .byte 1
buttons: .byte 0
last_buttons: .byte 0
stroke: .byte 0
joy: .byte 255
old_mx: .byte 0
old_my: .byte 0
old_key: .byte 0
reu_present: .byte 0
capacity: .word 0
next_slot: .word 0
undo_count: .word 0
slot: .word 0
probe_bank: .byte 0
candidate: .byte 0
probe_base: .byte 0
probe_other: .byte 0
probe_result: .byte 0
.include "src/drawing.inc"
.include "src/filled-rect.inc"
.include "src/brush.inc"
.include "src/brush-preview.inc"
.include "src/disk.inc"
.include "src/vram.inc"
.include "src/worker-data.inc"
.include "src/toolbox-core.inc"
.include "src/creative-tools.inc"
.include "src/pointer.inc"
.include "src/paths.inc"
.include "src/review-core.inc"
.include "build/tables.inc"
chrome_stream = $c800
.include "src/reu-kernel.inc"
.include "src/layers.inc"
.include "src/menu-cache.inc"
.include "src/boot-unpack.inc"
.include "src/shade-index.inc"
.include "src/gradient-span.inc"
.include "src/gradient-conics-tail.inc"
range_config:
range_index: .byte 0
gradient_mode: .byte 0
shade_mode: .byte 0
range_cycle: .byte 0
range_records: .byte 0,15,6,0,0,15,6,0,0,15,6,0,0,15,6,0

main_code_end:
.org $4000
.org $8000
.include "src/project-module.inc"
.org $bd00
ui_events_start:
.include "src/toolbox-events.inc"
ui_events_end:
.org $c100
extension_start:
.include "src/worker-host.inc"
extension_end:
.org $c700
.include "build/ui-actions.inc"
ui_actions_end:

 .org $cb00
.org $cf00
palette_module_end:
 .org $cf00
.incbin "build/extra-strings-1.bin"
.org $d000
geometry_start:
.include "src/geometry.inc"
.include "src/flood.inc"
.include "src/filled-conics.inc"
.include "src/curve-engine.inc"
geometry_end:
.org $e800
.include "src/palette.inc"
.include "src/reu-data.inc"
.org $f000
geometry_host_start:
.include "src/geometry-host.inc"
geometry_host_end:

.org $f400
ui_render_start:
.include "src/toolbox-render.inc"
.include "build/ui-tables.inc"
ui_render_end:

.org $f800
ui_data_start:
.include "build/ui-data.inc"
ui_data_end:
.include "src/ui-extra.inc"
ui_extra_end:
.org $fd00
pointer_patterns:
.incbin "build/pointer.bin"
.org $fe00
path_math_start:
.include "src/path-math.inc"
path_math_end:
relocate_palette_byte:
    lda $7000,x
    sta $e800,x
    lda $7100,x
    sta $e900,x
    lda $7200,x
    sta $ea00,x
    lda $7300,x
    sta $eb00,x
    lda $7400,x
    sta $ec00,x
    lda $7500,x
    sta $ed00,x
    lda $7600,x
    sta $ee00,x
    lda $7700,x
    sta $ef00,x
    rts
.org $ff00
creative_resident_end:
.incbin "build/extra-strings-2.bin"
.include "src/uniform-draw.inc"
ff_extra_end:
