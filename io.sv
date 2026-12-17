module io #(parameter integer HZ=50000000)(
    input logic clk,reset,rx,take,send, input logic [7:0] data,
    output logic tx,valid, busy, output logic [7:0] received,
    output logic [2:0] led);
    localparam integer BIT_TICKS=(HZ+57600)/115200;
    logic sync, line;
    logic [7:0] shift;
    logic [9:0] frame;
    integer rtime, rbit, ttime, left;
    assign tx=frame[0];
    assign busy=left!=0;
    always_ff @(posedge clk) begin
        sync<=rx;
        line<=sync;
        if(reset) begin
            rbit<=0; valid<=0; left<=0; frame<='1; led<=0;
            sync<=1; line<=1;
        end else begin
            if(take) valid<=0;
            if(!rbit) begin
                if(!line) begin rtime<=BIT_TICKS/2-1; rbit<=1; end
            end else if(rtime!=0) rtime<=rtime-1;
            else begin
                rtime<=BIT_TICKS-1;
                rbit<=rbit+1;
                if(rbit==1) begin
                    if(line) rbit<=0;
                end else if(rbit<=9) shift<={line,shift[7:1]};
                else begin
                    rbit<=0;
                    if(line) begin valid<=1; received<=shift; end
                end
            end
            if(send && !busy) begin
                frame<={1'b1,data,1'b0}; left<=10; ttime<=BIT_TICKS-1;
                case(data)
                    0: led<=3'b001;
                    1: led<=3'b010;
                    2: led<=3'b100;
                    default: led<=3'b111;
                endcase
            end else if(busy) begin
                if(ttime!=0) ttime<=ttime-1;
                else begin
                    frame<={1'b1,frame[9:1]}; left<=left-1; ttime<=BIT_TICKS-1;
                end
            end
        end
    end
endmodule
