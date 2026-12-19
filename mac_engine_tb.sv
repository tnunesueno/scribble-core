// Checks mac_engine alone, without the CPU: python host.py test
module mac_tb;
    parameter integer LANES=16;
    logic clk=0,reset=1,store=0;
    logic [15:0] addr=0;
    logic [31:0] data=0;
    logic [3:0] mask=0;
    wire [31:0] q;
    logic signed [7:0] x [0:2047];
    integer sums=0,cycles=0;
    mac_engine #(LANES) dut(clk,reset,store,addr,data,mask,q);
    always #1 clk=~clk;
    always @(posedge clk) cycles<=cycles+1;

    task automatic write(input logic [15:0] where, input logic [31:0] value,
                         input logic [3:0] bytes);
        addr=where; data=value; mask=bytes; store=1;
        @(negedge clk);
        store=0;
    endtask

    // extreme=1 uses -128 everywhere, the largest possible products.
    task automatic check(input integer base,n,rows,extreme);
        integer expected,start;
        logic signed [7:0] weight;
        for (int i=0;i<n*LANES;i++) begin
            x[i]=extreme ? -128 : $random;
            write(i,{4{x[i]}},4'b0001<<(i%4));       // byte stores, like the CPU
        end
        for (int i=0;i<n*rows;i++)
            for (int k=0;k<LANES;k++)
                dut.weights[base+i][8*k +: 8]=extreme ? 8'h80 : $random;
        write(16'h0804,base,15);
        write(16'h0808,n,15);
        write(16'h080c,rows,15);
        write(16'h0800,1,15);
        start=cycles;
        if(q!==1) $fatal(1,"Engine did not start");
        while(q!==0) begin
            @(negedge clk);
            if(cycles-start>n*rows+10) $fatal(1,"Engine did not finish");
        end
        $display("LANES=%0d length=%0d rows=%0d: %0d cycles",LANES,n,rows,cycles-start);
        for (int r=0;r<rows;r++) begin
            expected=0;
            for (int i=0;i<n*LANES;i++) begin
                weight=dut.weights[base+r*n+i/LANES][8*(i%LANES) +: 8];
                expected=expected+weight*x[i];
            end
            addr=16'h1000+4*r;
            #0.1;
            if($signed(q)!==expected) $fatal(1,"Row %0d: expected %0d, got %0d",r,expected,$signed(q));
            sums=sums+1;
        end
        addr=16'h0800;
        @(negedge clk);
    endtask

    // Only byte 0 is ever written. The other lanes hold padding, whose zero
    // weights must give a clean sum. Run first, while the vector is untouched.
    task automatic check_padding;
        write(0,32'd7,4'b0001);
        dut.weights[0]=3;
        write(16'h0804,0,15);
        write(16'h0808,1,15);
        write(16'h080c,1,15);
        write(16'h0800,1,15);
        while(q!==0) @(negedge clk);
        addr=16'h1000;
        #0.1;
        if(q!==21) $fatal(1,"Padding: expected 21, got %h",q);
        sums=sums+1;
        addr=16'h0800;
        @(negedge clk);
    endtask

    initial begin
        repeat(3) @(negedge clk);
        reset=0;
        check_padding();
        check(0,1,1,0);                 // smallest job
        check(5,1,40,0);                // a new row every clock
        check(100,9,32,0);              // like a convolution
        check(7,2048/LANES,3,1);        // full vector, extreme values
        check(0,2,512,0);               // every result slot
        check(163840/LANES-12,4,3,0);   // end of weight memory
        $display("PASS %0d sums",sums);
        $finish;
    end
endmodule
