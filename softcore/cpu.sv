module cpu #(parameter integer HZ=50000000)(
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
    wire [3:0] mask=store && addr<65536 ? enables<<addr[1:0] : 0;
    wire valid,busy;
    wire [7:0] received;
    wire [31:0] load=addr==65536 ? {30'b0,busy,valid} :
                     addr==65540 ? {24'b0,received} :
                     addr==65544 ? cycles : q>>offset;
    isa decode(ins,imm);
    memory mem(clk,pc[15:0],addr[15:0],b<<offset,mask,ins,q);
    accelerator lanes(a,b,dot);
    io #(HZ) uart(clk,reset,rx,op==3 && addr==65540,
                  store && addr==65540,b[7:0],tx,valid,busy,received,led);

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
        if(reset) begin pc<=0; cycles<=0; end
        else begin
            cycles<=cycles+1;
            pc<=next_pc;
            if(writeback && rd!=0) regs[rd]<=result;
        end
    end
endmodule
