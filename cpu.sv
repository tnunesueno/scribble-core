module cpu #(parameter integer HZ=50000000, LANES=16)(
    input logic clk,reset,rx, output logic tx, output logic [2:0] led);
    logic [31:0] pc,next_pc,regs[0:31],result,cycles;
    wire [31:0] ins,imm,q,dot;
    wire [6:0] op=ins[6:0];
    wire [2:0] f=ins[14:12];
    wire [4:0] rd=ins[11:7];
    wire [31:0] a=ins[19:15]==0 ? 0 : regs[ins[19:15]];
    wire [31:0] b=ins[24:20]==0 ? 0 : regs[ins[24:20]];
    wire [31:0] y=op==7'h13 ? imm : b;
    wire [31:0] addr=a+imm;
    wire [4:0] offset={addr[1:0],3'b0};
    wire [3:0] enables=f==0 ? 4'b0001 : f==1 ? 4'b0011 : 4'b1111;
    wire store=!reset && op==7'h23;
    wire [3:0] bytes=enables<<addr[1:0];
    wire [3:0] mask=store && addr<32'h30000 ? bytes : 0;
    wire engine=addr[31:16]==16'h0004;   // 0x40000-0x4ffff belongs to the MAC engine
    wire [31:0] engine_q;
    wire valid,busy;
    wire [7:0] received;
    wire [31:0] load=addr==32'h30000 ? {30'b0,busy,valid} :
                     addr==32'h30004 ? {24'b0,received} :
                     addr==32'h30008 ? cycles :
                     engine ? engine_q : q>>offset;
    // RAM answers one clock after it sees an address. Sending the next PC early
    // keeps fetches at one per clock. A load holds the PC for one extra clock.
    logic loaded;
    wire stall=op==7'h03 && !loaded;
    wire [31:0] fetch=reset ? 0 : stall ? pc : next_pc;
    isa decode(ins,imm);
    memory mem(clk,fetch[17:0],addr[17:0],b<<offset,mask,ins,q);
    accelerator lanes(a,b,dot);
    mac_engine #(LANES) mac(clk,reset,store && engine,addr[15:0],b<<offset,bytes,engine_q);
    io #(HZ) uart(clk,reset,rx,op==3 && loaded && addr==32'h30004,
                  store && addr==32'h30004,b[7:0],tx,valid,busy,received,led);

    logic writeback,branch;
    always_comb begin
        next_pc=pc+4;
        result=0;
        writeback=1;
        branch=0;
        case(op)
            7'h37: result=imm;
            7'h17: result=pc+imm;
            7'h6f: begin result=pc+4; next_pc=pc+imm; end
            7'h67: begin result=pc+4; next_pc=addr & 32'hfffffffe; end
            7'h23: writeback=0;
            7'h0b: result=dot;
            7'h03: case(f)
                0: result={{24{load[7]}},load[7:0]};
                1: result={{16{load[15]}},load[15:0]};
                4: result={24'b0,load[7:0]};
                5: result={16'b0,load[15:0]};
                default: result=load;
            endcase
            7'h63: begin
                writeback=0;
                case(f)
                    0: branch=a==b;
                    1: branch=a!=b;
                    4: branch=$signed(a)<$signed(b);
                    5: branch=$signed(a)>=$signed(b);
                    6: branch=a<b;
                    7: branch=a>=b;
                    default: branch=0;
                endcase
                if(branch) next_pc=pc+imm;
            end
            7'h13,7'h33: case(f)
                0: result=(op==7'h33 && ins[30]) ? a-y : a+y;
                1: result=a<<y[4:0];
                2: result={31'b0,$signed(a)<$signed(y)};
                3: result={31'b0,a<y};
                4: result=a^y;
                5: if(ins[30]) result=$signed(a)>>>y[4:0]; else result=a>>y[4:0];
                6: result=a|y;
                7: result=a&y;
            endcase
            default: begin writeback=0; next_pc=pc; end
        endcase
    end
    always_ff @(posedge clk) begin
        if(reset) begin pc<=0; cycles<=0; loaded<=0; end
        else begin
            cycles<=cycles+1;
            loaded<=stall;
            pc<=fetch;
            if(writeback && !stall && rd!=0) regs[rd]<=result;
        end
    end
endmodule

// Simulation only. Exercise the pins a host would actually use.
`ifdef SIM
module tb;
    parameter integer LANES = 16;
    localparam integer TICKS = 8;
    logic clk=0, reset=1, rx=1;
    wire tx;
    wire [2:0] led;
    logic [7:0] pixels [0:783];
    logic [15:0] expected [0:2];
    logic [31:0] sums [0:344];
    logic [7:0] lo, hi;
    cpu #(115200*TICKS,LANES) dut(clk,reset,rx,tx,led);
    always #1 clk = ~clk;

    task automatic send_byte(input logic [7:0] value);
        rx=0;
        repeat(TICKS) @(negedge clk);
        for (int i=0; i<8; ++i) begin
            rx=value[i];
            repeat(TICKS) @(negedge clk);
        end
        rx=1;
        repeat(TICKS) @(negedge clk);
    endtask

    task automatic read_byte(output logic [7:0] value);
        @(negedge tx);
        repeat(TICKS+TICKS/2) @(negedge clk);
        for (int i=0; i<8; ++i) begin
            value[i]=tx;
            repeat(TICKS) @(negedge clk);
        end
        if (tx !== 1) $fatal(1,"Bad stop bit");
    endtask

    initial begin
        $readmemh("pixels.hex",pixels);
        $readmemh("expected.hex",expected);
        repeat(5) @(negedge clk);
        reset=0;
        for (int i=0; i<784; ++i) send_byte(pixels[i]);
        for (int rank=0; rank<3; ++rank) begin
            read_byte(lo);
            read_byte(hi);
            if ({hi,lo} !== expected[rank])
                $fatal(1,"Expected %d, received %d",expected[rank],{hi,lo});
            $display("Guess %0d = %0d",rank+1,{hi,lo});
        end
        // The engine still holds the last layer's sums. Check all 345 of them.
        if ($test$plusargs("mac")) begin
            $readmemh("sums.hex",sums);
            for (int i=0; i<345; ++i)
                if (dut.mac.results[i] !== sums[i])
                    $fatal(1,"Class %0d: expected sum %h, engine has %h",i,sums[i],dut.mac.results[i]);
            $display("All 345 engine sums match NumPy");
        end
        $display("PASS total_cycles=%0d",dut.cycles);
        $finish;
    end

    initial begin
        repeat(200000000) @(posedge clk);
        $fatal(1,"UART timeout at PC %h",dut.pc);
    end
endmodule
`endif
