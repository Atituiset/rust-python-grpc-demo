#[derive(Clone, PartialEq, ::prost::Message)]
pub struct DataItem {
    #[prost(int32, tag="1")]
    pub id: i32,
    #[prost(string, tag="2")]
    pub name: String,
    #[prost(int32, tag="3")]
    pub value: i32,
}

#[derive(Clone, PartialEq, ::prost::Message)]
pub struct DataResponse {
    #[prost(message, repeated, tag="1")]
    pub items: Vec<DataItem>,
    #[prost(string, tag="2")]
    pub timestamp: String,
}

#[derive(Clone, PartialEq, ::prost::Message)]
pub struct Empty {}

pub struct DataServiceClient {
    channel: tonic::transport::Channel,
}

impl DataServiceClient {
    pub async fn connect(dst: &'static str) -> Result<Self, tonic::transport::Error> {
        let channel = tonic::transport::Channel::from_static(dst)
            .connect()
            .await?;
        Ok(Self { channel })
    }

    pub async fn get_data(&mut self) -> Result<tonic::Response<DataResponse>, tonic::Status> {
        use tonic::codec::ProstCodec;

        let request = tonic::Request::new(Empty {});
        let mut client = tonic::client::Grpc::new(self.channel.clone());

        client.ready().await.map_err(|e| {
            tonic::Status::new(tonic::Code::Unknown, format!("Service not ready: {}", e))
        })?;

        let codec = ProstCodec::default();
        let path = http::uri::PathAndQuery::from_static("/data.DataService/GetData");

        client.unary(request, path, codec).await
    }
}
